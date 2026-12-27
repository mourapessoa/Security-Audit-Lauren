package lauren

import (
	"bytes"
	"context"
	"encoding/json"
	"io"
	"io/fs"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"testing"
)

// All projects in this suite are throwaway fixtures. No project code is run.
func fixtureFiles(t *testing.T, dir string, files map[string]string) {
	t.Helper()
	for name, content := range files {
		file := filepath.Join(dir, name)
		if err := os.MkdirAll(filepath.Dir(file), 0700); err != nil {
			t.Fatal(err)
		}
		if err := os.WriteFile(file, []byte(content), 0600); err != nil {
			t.Fatal(err)
		}
	}
}

func TestOneCommand(t *testing.T) {
	l := fresh(t)
	home := t.TempDir()
	t.Setenv("HOME", home)
	t.Setenv("USERPROFILE", home)
	t.Setenv("PATH", "")
	fixtureFiles(t, l.project, map[string]string{
		"server/go.mod": "module example.invalid/sample\nrequire github.com/gin-gonic/gin v1.0.0\n",
		"server/go.sum": "fixture", "server/api/auth/login_test.go": "package demo\n// ignore this private-comment",
		"ui/package.json": `{"dependencies":{"react":"fixture","openai":"fixture","private-library":"fixture"}}`,
		"ui/yarn.lock":    "fixture", "ui/src/payments/webhook.ts": "fixture",
		"service/migration.sql": "fixture", "Dockerfile": "fixture", "infra/app.tf": "fixture",
		"android/app.kt": "fixture", "auth/session.graphql": "fixture", "queue/worker.rs": "fixture",
		"SECURITY.md": "fixture", ".github/CODEOWNERS": "fixture", ".github/workflows/test.yml": "fixture",
		".env": "ignored", "vendor/x.go": "ignored",
	})
	before := discover(l.project, maxEntries)
	var out, live bytes.Buffer
	rc := Run([]string{"audit", l.project, "--depth", "expert", "--format", "json"}, nil, &out, &live)
	if rc != 0 {
		t.Fatal(live.String())
	}
	var r struct {
		Audit, State, Depth string
		Discovery           discovery
		Advice              advice
		Selection           selection
		Counts              map[string]int
		Results, Evidence   []event
		Tests               []*test
		Findings            []*finding
		Total, Processed    int
	}
	if err := json.Unmarshal(out.Bytes(), &r); err != nil {
		t.Fatal(err)
	}
	if r.State != "closed" || !strings.HasPrefix(r.Audit, "auto-") || r.Depth != "EXPERT" || r.Advice.Status != "offline" || r.Total != r.Processed || len(r.Results) != r.Total || len(r.Tests) != r.Total || r.Counts["PASSED"] != 8 || len(r.Evidence) != 8 || r.Counts["NEEDS_REVIEW"] != r.Total-8 || len(r.Findings) != 0 {
		t.Fatal(live.String())
	}
	if !strings.Contains(live.String(), "100%") || !strings.Contains(live.String(), "revisão") || strings.Contains(out.String(), "private-") || strings.Contains(out.String(), "example.invalid") || strings.Contains(out.String(), "login_test.go") {
		t.Fatal("presentation or minimization")
	}
	if before.Digest != discover(l.project, maxEntries).Digest || before.Digest != r.Discovery.Digest || r.Discovery.Read != 3 || r.Discovery.Excluded != 2 || len(r.Discovery.Frameworks) != 3 {
		t.Fatal(r.Discovery)
	}
	seen := map[string]bool{}
	for _, item := range r.Tests {
		if seen[item.Check] || item.Check == "" || r.Selection.Reasons[item.Check] == "" || len(item.Results) != 1 {
			t.Fatal(item)
		}
		seen[item.Check] = true
	}
	for _, id := range strings.Fields("infra.container cloud.orchestration ai.agency auth.mfa api.tenant api.graphql api.webhook business.payment concurrency.race microservices.identity mobile.storage frontend.storage data.tenant code.ci dependencies.locks") {
		if !seen[id] {
			t.Fatal(id)
		}
	}
	if seen["iot.firmware"] {
		t.Fatal("irrelevant category")
	}
}

func TestInterruptResumeLocal(t *testing.T) {
	l := fresh(t)
	fixtureFiles(t, l.project, map[string]string{"server.go": "package example"})
	args := []string{l.project, "--state", l.state, "--audit", "demo"}
	r := localRun{options: parseAudit(args)}
	r.start(t.Context(), nil)
	p, finished := r.step(r.Summary.observations())
	if finished || p.Done != 1 || p.Check != "code.snapshot" || p.Passed != 1 {
		t.Fatal(p)
	}
	l.run("plan", nil, true)
	report := l.run("report", nil, false).(object)
	if report["processed"] != 1 || report["depth"] != "DEEP" {
		t.Fatal("checkpoint")
	}
	resume := append(slices.Clone(args), "--resume")
	var out, live bytes.Buffer
	run := func(params ...string) int { return Run(append([]string{"audit"}, params...), nil, &out, &live) }
	if run(args...) != 2 || run(append(slices.Clone(resume), "--depth", "standard")...) != 2 {
		t.Fatal("resume guard")
	}
	if run(resume...) != 0 || !strings.Contains(out.String(), "[PASSED] code.snapshot") || !strings.Contains(out.String(), "[NEEDS_REVIEW] code.validation") {
		t.Fatal(live.String())
	}
	if strings.Contains(live.String(), "code.snapshot") {
		t.Fatal("repeated a completed item")
	}
	before := encode(l.run("history", nil, false))
	if run(resume...) != 0 || !bytes.Equal(before, encode(l.run("history", nil, false))) {
		t.Fatal("closed run mutated")
	}
	fixtureFiles(t, l.project, map[string]string{"second.py": "sample"})
	if run(resume...) != 2 || !strings.Contains(live.String(), "Inventário alterado") {
		t.Fatal("changed snapshot accepted")
	}
}

func TestAutomaticGuards(t *testing.T) {
	l := fresh(t)
	for _, opts := range [][]string{nil, {"--resume"}, {l.project, "--resume"}, {l.project, "--unknown"}, {l.project, "--depth", "extreme"}, {l.project, "--format", "xml"}, {l.project, "--provider", "openai", "--model", "mock"}, {l.project, "--allow-ai"}, {l.project, "--provider", "other", "--model", "mock", "--allow-ai"}, {l.project, "--state", filepath.Join(l.project, "state")}, {l.project, "--provider", "ollama", "--model", "invalid\n", "--allow-ai"}, {l.project, "--audit", "a", "--resume", "--provider", "ollama", "--model", "mock", "--allow-ai"}} {
		if runAudit(opts, io.Discard, io.Discard) != 2 {
			t.Fatal(opts)
		}
	}
	l.run("init", config(), false)
	if runAudit([]string{l.project, "--state", l.state, "--resume", "--audit", "demo"}, io.Discard, io.Discard) != 2 {
		t.Fatal("manual state taken over")
	}
}

func TestDiscoveryLimits(t *testing.T) {
	dir := t.TempDir()
	fixtureFiles(t, dir, map[string]string{"go.mod": "not a module\n", "src/package.json": "null", "app/package.json": `{"dependencies":[]}`, "api/bad.go": "broken", "huge.go": strings.Repeat(" ", 2<<20+1), "priv.pem": "do not read", "a.go": "package foo"})
	if err := os.Link(filepath.Join(dir, "a.go"), filepath.Join(dir, "copy.go")); err != nil {
		t.Fatal(err)
	}
	if err := os.Symlink(t.TempDir(), filepath.Join(dir, "other")); err != nil {
		t.Fatal(err)
	}
	d := discover(dir, maxEntries)
	if d.Invalid != 3 || d.Unreadable != 1 || d.Excluded != 4 || d.Parsed != 0 || d.GoFiles != 2 || d.observations()["code.snapshot"].Confirmed {
		t.Fatal(d)
	}
	if !discover(dir, 1).Limited {
		t.Fatal("entry limit")
	}
	if _, ok := d.selectChecks("STANDARD").Reasons["code.owners"]; ok {
		t.Fatal("standard")
	}
	root, err := os.OpenRoot(dir)
	if err != nil {
		t.Fatal(err)
	}
	defer root.Close()
	info, err := root.Stat("go.mod")
	if err != nil {
		t.Fatal(err)
	}
	for _, file := range []string{"missing", "api/bad.go"} {
		if _, ok := readLocal(root, file, info, 100); ok {
			t.Fatal(file)
		}
	}
	d = survey(root, maxEntries, func(_ fs.FS, _ string, fn fs.WalkDirFunc) error {
		if err := fn("lost", nil, fs.ErrPermission); err != nil {
			t.Fatal(err)
		}
		return fn("missing", lostEntry{fs.FileInfoToDirEntry(info)}, nil)
	})
	if d.Unreadable != 2 {
		t.Fatal(d)
	}
}

type lostEntry struct{ fs.DirEntry }

func (lostEntry) Info() (fs.FileInfo, error) { return nil, fs.ErrNotExist }
func TestAutoCancellation(t *testing.T) {
	l := fresh(t)
	ctx, cancel := context.WithCancel(t.Context())
	cancel()
	r := localRun{options: options{Project: l.project, State: l.state, ID: "demo", Provider: "off"}}
	defer func() {
		if _, ok := recover().(refusal); !ok {
			t.Fatal("no cancellation")
		}
		if l.run("report", nil, false).(object)["processed"] != 0 {
			t.Fatal("task started after cancellation")
		}
	}()
	r.run(ctx, nil, io.Discard)
}

func TestPolyglotRouting(t *testing.T) {
	l := fresh(t)
	fixtureFiles(t, l.project, map[string]string{
		"internal.go":             "package example\nimport (\"net/http\"; \"database/sql\")",
		"rust/Cargo.toml":         "[dependencies]\naxum = \"fixture\"",
		"python/requirements.txt": "fastapi\nsqlalchemy\n",
		"jvm/pom.xml":             "<groupId>org.springframework</groupId>",
		"jvm/build.gradle.kts":    "implementation(\"io.ktor:ktor-server-core\")",
		"app/composer.json":       `{"require":{"laravel/framework":"fixture"}}`,
	})
	d := discover(l.project, maxEntries)
	want := []string{"Axum", "FastAPI", "Ktor", "Laravel", "SQLAlchemy", "Spring"}
	if !slices.Equal(d.Frameworks, want) || d.Signals["api"] != 1 || d.Signals["database"] != 1 || d.LockExpected != 2 || d.Manifests != 1 {
		t.Fatal(d)
	}
	plan := d.selectChecks("STANDARD")
	if plan.Reasons["api.auth"] == "" || plan.Reasons["data.tenant"] == "" || d.observations()["dependencies.locks"].Confirmed {
		t.Fatal("routing or lock evaluation")
	}
}

func TestLiveDashboard(t *testing.T) {
	t.Setenv("TERM", "xterm")
	var b bytes.Buffer
	progress{Done: 2, Total: 4, Passed: 1, Unclear: 1, Evidence: 2, Check: "code.tests"}.display(&b, true)
	if !strings.Contains(b.String(), "\r\x1b[2K[======......] 2/4 OK 1 REV 1 EV 2 FIX 0/0 code.tests") || isTerminal(&b) {
		t.Fatal(b.String())
	}
	sink, err := os.OpenFile(os.DevNull, os.O_WRONLY, 0)
	if err != nil {
		t.Fatal(err)
	}
	defer sink.Close()
	l := fresh(t)
	if !isTerminal(sink) || runAudit([]string{l.project, "--state", l.state}, io.Discard, sink) != 0 {
		t.Fatal("terminal")
	}
	t.Setenv("TERM", "dumb")
	if isTerminal(sink) {
		t.Fatal("plain text fallback")
	}
}

func TestAuditBanner(t *testing.T) {
	t.Setenv("NO_COLOR", "1")
	o := parseAudit([]string{"."})
	render := func(o options, interactive bool) string {
		var b strings.Builder
		o.banner(&b, interactive)
		return b.String()
	}
	plain := render(o, true)
	for _, part := range []string{"▄█▄         LAUREN  //  SECURITY AUDIT", "▀█▄  ██████ ▄█▀", "versão   v" + version, "nova auditoria", "somente leitura"} {
		if !strings.Contains(plain, part) {
			t.Fatalf("missing %q in %q", part, plain)
		}
	}
	if strings.Contains(plain, "\x1b") || render(o, false) != "" {
		t.Fatal("NO_COLOR or non-interactive output")
	}
	t.Setenv("NO_COLOR", "")
	colored := render(o, true)
	if !strings.HasPrefix(colored, "\x1b[92m") || !strings.Contains(colored, "\x1b[96mLAUREN") ||
		!strings.HasSuffix(colored, "\x1b[0m\n\n") ||
		strings.NewReplacer("\x1b[92m", "", "\x1b[96m", "", "\x1b[0m", "").Replace(colored) != plain {
		t.Fatalf("unexpected color rendering: %q", colored)
	}
	resume := parseAudit([]string{".", "--audit", "demo", "--resume"})
	if got := render(resume, true); !strings.Contains(got, "retomada") || strings.Contains(got, "nova auditoria") {
		t.Fatal(got)
	}
	for _, args := range [][]string{{".", "--no-banner"}, {".", "--format", "json"}} {
		if got := render(parseAudit(args), true); got != "" {
			t.Fatalf("unexpected banner for %v: %q", args, got)
		}
	}
}
