package lauren

import (
	"bytes"
	"encoding/json"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"sync"
	"testing"
)

type lab struct {
	t              *testing.T
	project, state string
}

func fresh(t *testing.T) lab {
	p := t.TempDir()
	return lab{t, p, filepath.Join(t.TempDir(), "private")}
}
func (l lab) run(op string, payload any, refuse bool) any {
	l.t.Helper()
	if payload == nil {
		payload = object{}
	}
	v, e := transact(op, l.project, l.state, "demo", encode(payload))
	if refuse != (e != nil) {
		l.t.Fatalf("%s expected refusal=%v, err=%v", op, refuse, e)
	}
	return v
}
func config() setup {
	return setup{authorization: authorization{true, "review"}, Policy: "go-only", Goal: "Check return", Architecture: "Synthetic application",
		Assets: []asset{{Key: "lab", Kind: "application", Source: "fixture", Files: []string{"a.go"}, Checks: []string{"code.validation"}, Confidence: "observed"}}}
}
func reply(t *task) response {
	return response{rules.Contract, t.ID, t.Worker, result{Outcome: "approved", Confidence: "high", Summary: "Reviewed", Recommendation: "Maintain", Limitation: "Fixture",
		Review:   map[string]string{"condition": "A", "variations": "B", "boundaries": "C"},
		Evidence: []proof{{"code", "a.go:4", "Fixture", "Observed", "manual", "high", "verified"}}}}
}

func TestDemo(t *testing.T) {
	t.Setenv("PATH", "")
	v, e := demo()
	if e != nil {
		t.Fatal(e)
	}
	r := v.(object)
	c := r["counts"].(map[string]int)
	if c["FAILED"] != 1 || c["PASSED"] != 1 || len(r["evidence"].([]event)) != 4 || r["tasks"] != 4 || r["state"] != "closed" {
		t.Fatal(r)
	}
}
func TestCatalog(t *testing.T) {
	if len(rules.Controls) != 526 || len(expand("application", []string{"bigtry", "bigtry-down", "bigtry"})) != 400 {
		t.Fatal("catalog")
	}
	for _, c := range rules.Controls {
		if read("agents/workers/"+c.Worker+".md") == "" {
			t.Fatal(c.Worker)
		}
	}
	cases := map[string]string{"go.work": "go", "x.go": "go", "A.java": "java", "build.gradle.kts": "kotlin", "lib.rs": "rust", "m.py": "python", "a.tsx": "typescript", "b.js": "javascript", "c.php": "php", "lib.rs.txt": ""}
	for f, expected := range cases {
		if language(f) != expected || expected != "" && len(rules.Topics[expected]) < 2 {
			t.Fatal(f)
		}
	}
}
func TestMetadataOptIn(t *testing.T) {
	l := fresh(t)
	s := config()
	if err := os.WriteFile(filepath.Join(l.project, "a.go"), []byte("package sample\nimport \"fmt\"\n// private-comment"), 0600); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(l.project, "go.mod"), []byte("module example.invalid/x\ngo 1.25\nrequire (\nexample.invalid/dep v1.0.0\n)\n"), 0600); err != nil {
		t.Fatal(err)
	}
	s.Inspect = true
	s.Assets[0].Files = []string{"go.mod", "a.go"}
	l.run("init", s, false)
	info := l.run("inventory", nil, false).(object)
	m := info["metadata"].([]metadata)
	if len(m) != 2 || m[0].Imports != 1 || m[1].GoVersion != "1.25" || m[1].Requires != 1 {
		t.Fatal(m)
	}
	files, _ := os.ReadDir(l.project)
	if len(files) != 2 {
		t.Fatal("modified project")
	}
	b, _ := os.ReadDir(l.state)
	data, _ := os.ReadFile(filepath.Join(l.state, b[0].Name()))
	if bytes.Contains(data, []byte("private-comment")) || bytes.Contains(data, []byte("example.invalid")) {
		t.Fatal("raw input stored")
	}
	t.Setenv("PATH", "")
	rt := l.run("runtime", nil, false).(object)
	if rt["languages"].(map[string]object)["go"]["on_path"] != false {
		t.Fatal("tool presence")
	}
}
func TestScopeAndState(t *testing.T) {
	l := fresh(t)
	s := config()
	s.Authorized = false
	l.run("init", s, true)
	if _, e := os.Stat(l.state); !os.IsNotExist(e) {
		t.Fatal("unauthorized state")
	}
	for _, name := range []string{"a.py", "../a.go", "a/../b.go", ".git/a.go", "/tmp/a.go", "a.go:2"} {
		s = config()
		s.Assets[0].Files = []string{name}
		l.run("init", s, true)
	}
	s = config()
	s.Inspect = true
	if err := os.Symlink(filepath.Join(l.project, "go.mod"), filepath.Join(l.project, "a.go")); err != nil {
		t.Fatal(err)
	}
	l.run("init", s, true)
	s.Assets[0].Approval = true
	l.run("init", s, true)
	s = config()
	s.Assets[0].Depends = []string{"lab"}
	l.run("init", s, true)
	s = config()
	s.Goal = "token=redacted"
	l.run("init", s, true)
	s = config()
	if _, err := transact("init", l.project, filepath.Join(l.project, "private"), "demo", encode(s)); err == nil {
		t.Fatal("state in project")
	}
	l.run("init", s, false)
	l.run("init", s, true)
	if _, err := transact("report", t.TempDir(), l.state, "demo", []byte("{}")); err == nil {
		t.Fatal("cross-project")
	}
	if _, err := transact("report", l.project, l.state, "other", []byte("{}")); err == nil {
		t.Fatal("cross-audit")
	}
	files, _ := os.ReadDir(l.state)
	p := filepath.Join(l.state, files[0].Name())
	b, _ := os.ReadFile(p)
	if err := os.WriteFile(p, bytes.Replace(b, []byte("Check return"), []byte("different"), 1), 0600); err != nil {
		t.Fatal(err)
	}
	l.run("report", nil, true)
}
func TestPlannerAndApprovals(t *testing.T) {
	l := fresh(t)
	s := config()
	s.Assets[0].Priority = 5
	s.Assets[0].Depends = []string{"first"}
	s.Assets = append(s.Assets, asset{Key: "first", Kind: "api", Source: "sample", Checks: []string{"api.object"}, Confidence: "observed", Files: []string{"a.go"}, Approval: true, Priority: 1})
	l.run("init", s, false)
	assigned := l.run("plan", nil, false).(*task)
	if assigned.Worker != "authorization" || assigned.Asset != "first" || assigned.Status != "APPROVAL_REQUIRED" {
		t.Fatal(assigned)
	}
	p := object{"task": assigned.ID, "worker": assigned.Worker}
	l.run("packet", p, true)
	l.run("submit", reply(assigned), true)
	d := decision{authorization: authorization{true, "operator"}, Task: assigned.ID, Worker: assigned.Worker}
	l.run("approve", d, false)
	l.run("packet", p, false)
	r := reply(assigned)
	l.run("submit", r, false)
	next := l.run("plan", nil, false).(*task)
	if next.Asset != "lab" {
		t.Fatal(next)
	}
	l.run("submit", reply(next), false)
	l.run("plan", nil, false)
	if len(l.run("graph", nil, false).(object)["relationships"].([]event)) != 1 {
		t.Fatal("dependency")
	}
}
func TestProofAndRetry(t *testing.T) {
	l := fresh(t)
	l.run("init", config(), false)
	assigned := l.run("plan", nil, false).(*task)
	msg := reply(assigned)
	msg.Worker = "other"
	l.run("submit", msg, true)
	msg = reply(assigned)
	msg.Result.Evidence = nil
	l.run("submit", msg, true)
	msg = reply(assigned)
	msg.Result.Evidence[0].Artifact = "other.go:4"
	l.run("submit", msg, true)
	msg = reply(assigned)
	msg.Result.Outcome = "issue"
	l.run("submit", msg, true)
	msg = reply(assigned)
	msg.Result.Outcome = "issue"
	msg.Result.Evidence[0].Validation = "observed"
	msg.Result.Findings = []issue{{"Title", "a.go:4", "confirmed", "Impact", "Fix", "HIGH", []int{0}}}
	l.run("submit", msg, true)
	if len(l.run("evidence", nil, false).([]event)) != 0 {
		t.Fatal("partial write")
	}
	msg = reply(assigned)
	a := l.run("submit", msg, false)
	b := l.run("submit", msg, false)
	if !bytes.Equal(encode(a), encode(b)) || len(l.run("evidence", nil, false).([]event)) != 1 {
		t.Fatal("duplicate")
	}
	msg.Result.Summary = "Different"
	l.run("submit", msg, true)
}
func TestGap(t *testing.T) {
	l := fresh(t)
	l.run("init", config(), false)
	assigned := l.run("plan", nil, false).(*task)
	msg := reply(assigned)
	msg.Result.Outcome = "needs-validation"
	i := 0
	msg.Result.Completion = &completion{Steps: []step{{File: "a.go", Topic: "go.transaction", Observed: "Not complete", State: "partial", Evidence: &i}}, Limit: 5}
	l.run("submit", msg, false)
	for n := 1; n <= 6; n++ {
		assigned := l.run("plan", nil, false).(*task)
		packet := l.run("packet", object{"task": assigned.ID, "worker": assigned.Worker}, false).(object)
		r := packet["test"].(*test).Review
		if r == nil || n <= 5 && r.Round != n || n == 6 && r.Phase != "refinement" {
			t.Fatal(n, r)
		}
		l.run("submit", reply(assigned), false)
	}
	l.run("plan", nil, false)
	if l.run("assessment-report", nil, false).(object)["total"] != float64(7) {
		t.Fatal("unexpected checklist")
	}
}
func TestConcurrentPlan(t *testing.T) {
	l := fresh(t)
	l.run("init", config(), false)
	var wg sync.WaitGroup
	for range 8 {
		wg.Add(1)
		go func() {
			defer wg.Done()
			_, err := transact("plan", l.project, l.state, "demo", []byte("{}"))
			if err != nil && !strings.Contains(err.Error(), "ocupado") {
				t.Error(err)
			}
		}()
	}
	wg.Wait()
	g := l.run("graph", nil, false).(object)
	if len(g["tasks"].([]*task)) != 1 {
		t.Fatal("duplicate dispatch")
	}
}
func TestCLI(t *testing.T) {
	l := fresh(t)
	cmd := func(op, body string) (int, object) {
		var out, errs bytes.Buffer
		status := Run([]string{op, "--project", l.project, "--audit", "lab", "--state", l.state}, strings.NewReader(body), &out, &errs)
		if status != 0 {
			return status, nil
		}
		var data object
		if json.Unmarshal(out.Bytes(), &data) != nil {
			t.Fatal(out.String())
		}
		return status, data
	}
	if s, _ := cmd("init", `{"authorized":false,"authorized":true}`); s == 0 {
		t.Fatal("duplicate key")
	}
	if s, _ := cmd("init", string(encode(config()))); s != 0 {
		t.Fatal("init")
	}
	_, first := cmd("plan", "")
	_, next := cmd("plan", "")
	if next["awaiting"] != first["task"] || !slices.Contains([]string{"code-analysis"}, first["worker"].(string)) {
		t.Fatal("resume")
	}
}

func TestFailureNotFinding(t *testing.T) {
	l := fresh(t)
	s := config()
	s.Limits.Cycles = 1
	l.run("init", s, false)
	first := l.run("plan", nil, false).(*task)
	d := decision{authorization: authorization{true, "review"}, Worker: first.Worker, Task: first.ID, Reason: "Fixture offline"}
	l.run("fail", d, false)
	r := l.run("report", nil, false).(object)
	if r["counts"].(map[string]int)["BLOCKED"] != 1 || len(r["findings"].([]*finding)) != 0 {
		t.Fatal("false finding")
	}
	l.run("retry", d, false)
	if l.run("plan", nil, false).(object)["limited"] != true {
		t.Fatal("budget")
	}
	l.run("budget", object{"authorized": true, "authorization_ref": "operator", "limits": object{"cycles": 3}}, false)
	second := l.run("plan", nil, false).(*task)
	if first.ID == second.ID || first.Test != second.Test {
		t.Fatal("retry")
	}
	l.run("retry", d, true)
	l.run("submit", reply(second), false)
}
