package lauren

import (
	"bytes"
	"encoding/json"
	"errors"
	"io"
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"testing"
	"testing/fstest"
	"testing/iotest"
)

func expectPanic(t *testing.T, want any, f func()) {
	t.Helper()
	defer func() {
		if got := recover(); got != want {
			t.Fatalf("panic = %v, want %v", got, want)
		}
	}()
	f()
}

func TestBrokenCatalogsFailClosed(t *testing.T) {
	const refs = base + "references/"
	for _, tc := range []struct {
		name, reason string
		files        fstest.MapFS
	}{
		{"missing", "missing embedded reference", fstest.MapFS{}},
		{"invalid", "invalid runtime policy", fstest.MapFS{refs + "runtime.json": {Data: []byte("{")}}},
		{"unmapped", "inconsistent control", fstest.MapFS{
			refs + "runtime.json":               {Data: []byte("{}")},
			refs + "vulnerability-checklist.md": {Data: []byte(read("references/vulnerability-checklist.md"))},
		}},
		{"truncated", "incomplete catalog", fstest.MapFS{
			refs + "runtime.json":               {Data: []byte(read("references/runtime.json"))},
			refs + "vulnerability-checklist.md": {}, refs + "organizational-security.md": {}, refs + "distributed-security.md": {},
			refs + "checklist-bigtry.md": {},
		}},
	} {
		t.Run(tc.name, func(t *testing.T) {
			expectPanic(t, tc.reason, func() { loadCatalog(tc.files) })
		})
	}
}

func TestAutoProfilesAndSharedMetadata(t *testing.T) {
	l := fresh(t)
	s := config()
	s.Policy = ""
	s.Assets[0].Files = []string{"a.go", "notes.txt"}
	l.run("init", s, false)
	if l.run("inventory", nil, false).(object)["policy"] != "auto" {
		t.Fatal("default policy")
	}
	info := l.run("runtime", nil, false).(object)
	langs := info["languages"].(map[string]object)
	if len(langs) != 1 || !reflect.DeepEqual(langs["go"]["files"], []string{"a.go"}) || !reflect.DeepEqual(info["unclassified"], []string{"notes.txt"}) {
		t.Fatal("unknown file classified as code")
	}
	checks := expand("api", nil)
	if !reflect.DeepEqual(checks, expand("api", []string{"api", "auth"})) {
		t.Fatal("wrong default controls")
	}
	l = fresh(t)
	s = config()
	s.Inspect = true
	shared := s.Assets[0]
	shared.Key = "second"
	s.Assets = append(s.Assets, shared)
	if err := os.WriteFile(filepath.Join(l.project, "a.go"), []byte("package sample\n"), 0600); err != nil {
		t.Fatal(err)
	}
	l.run("init", s, false)
	inv := l.run("inventory", nil, false).(object)
	if len(inv["assets"].([]asset)) != 2 || len(inv["metadata"].([]metadata)) != 1 {
		t.Fatal("expected one observation shared by two assets")
	}
}

func TestMissingGraphReferences(t *testing.T) {
	a := audit{}
	expectPanic(t, refusal("Ativo inválido."), func() { a.asset("unknown") })
	expectPanic(t, refusal("Teste inválido."), func() { a.test("unknown") })
	expectPanic(t, refusal("Achado inválido."), func() { a.finding("unknown") })
}

func TestUnexpectedPanicsPropagate(t *testing.T) {
	sentinel := errors.New("internal fault")
	expectPanic(t, sentinel, func() {
		var v any
		var err error
		defer recoverRefusal(&v, &err)
		panic(sentinel)
	})
}

func TestStateCreationAndInputErrors(t *testing.T) {
	l := fresh(t)
	// A component longer than NAME_MAX fails even for a privileged test user.
	path := filepath.Join(filepath.Dir(l.state), strings.Repeat("a", 4096))
	if _, err := transact("init", l.project, path, "demo", encode(config())); err == nil || !strings.Contains(err.Error(), "permissões") {
		t.Fatal(err)
	}
	l.run("init", config(), false)
	before := l.run("history", nil, false)
	l.run("unknown-operation", nil, true)
	for _, raw := range []string{`{"task":null}`, `{"task":"a","task":"b"}`, `{"Task":"a"}`, `{}{}`} {
		if _, err := transact("packet", l.project, l.state, "demo", []byte(raw)); err == nil || err.Error() != "Mensagem JSON inválida." {
			t.Fatalf("%s: %v", raw, err)
		}
	}
	if !reflect.DeepEqual(before, l.run("history", nil, false)) {
		t.Fatal("refused input changed history")
	}
}

func TestLabSetupErrors(t *testing.T) {
	missing := filepath.Join(t.TempDir(), "absent")
	for _, key := range []string{"TMPDIR", "TMP", "TEMP"} {
		t.Setenv(key, missing)
	}
	if v, err := demo(); v != nil || err == nil || err.Error() != "Sem área temporária." {
		t.Fatal(v, err)
	}
	for _, tc := range []struct{ file, want string }{
		{"project", "Falha na fixture."}, {"state", "Falha na validação do laboratório."},
	} {
		tmp := t.TempDir()
		file := filepath.Join(tmp, tc.file)
		if err := os.WriteFile(file, []byte("preserve"), 0600); err != nil {
			t.Fatal(err)
		}
		if v, err := runDemo(tmp); v != nil || err == nil || err.Error() != tc.want {
			t.Fatal(v, err)
		}
		if b, err := os.ReadFile(file); err != nil || string(b) != "preserve" {
			t.Fatal("fixture overwritten")
		}
	}
}

func TestCLIInformationAndDiagnostics(t *testing.T) {
	for _, op := range []string{"help", "skill", "version", "catalog", "demo"} {
		t.Run(op, func(t *testing.T) {
			var out, diagnostics bytes.Buffer
			if status := Run([]string{op}, nil, &out, &diagnostics); status != 0 || diagnostics.Len() != 0 {
				t.Fatal(status, diagnostics.String())
			}
			var data object
			switch op {
			case "help":
				if !strings.Contains(out.String(), "--project") {
					t.Fatal("missing command usage")
				}
			case "skill":
				if out.String() != read("references/go-only.md") {
					t.Fatal("wrong skill")
				}
			default:
				if err := json.Unmarshal(out.Bytes(), &data); err != nil {
					t.Fatal(err)
				}
				switch op {
				case "version":
					if data["version"] != version || data["contract"] != rules.Contract {
						t.Fatal(data)
					}
				case "catalog":
					if len(data["controls"].(object)) != len(rules.Controls) {
						t.Fatal("incomplete catalog")
					}
				case "demo":
					if data["state"] != "closed" || data["environment"] != "synthetic" {
						t.Fatal("incomplete demo")
					}
				}
			}
		})
	}
	for _, tc := range []struct {
		args  []string
		input io.Reader
		want  string
	}{
		{[]string{"init", "--unknown"}, strings.NewReader(""), "--project"},
		{[]string{"plan"}, strings.NewReader(strings.Repeat("x", 131073)), "128 KiB"},
		{[]string{"plan"}, iotest.ErrReader(io.ErrClosedPipe), "128 KiB"},
	} {
		var out, err bytes.Buffer
		if s := Run(tc.args, tc.input, &out, &err); s != 2 || out.Len() != 0 || !strings.Contains(err.String(), tc.want) {
			t.Fatal(s, err.String())
		}
	}
	l := fresh(t)
	l.run("init", config(), false)
	dev, err := os.Open(os.DevNull)
	if err != nil {
		t.Fatal(err)
	}
	defer dev.Close()
	var data bytes.Buffer
	if code := Run([]string{"plan", "--project", l.project, "--state", l.state, "--audit", "demo"}, dev, &data, io.Discard); code != 0 || !json.Valid(data.Bytes()) {
		t.Fatal("device input")
	}
	if code := Run([]string{"version"}, nil, dev, io.Discard); code != 2 {
		t.Fatal("write to read-only stream succeeded")
	}
}

func TestCheckpointVersionIndependentOfPatch(t *testing.T) {
	l := fresh(t)
	l.run("init", config(), false)
	paths, err := filepath.Glob(filepath.Join(l.state, "*.lauren.json"))
	if err != nil || len(paths) != 1 {
		t.Fatalf("checkpoint: %v %v", paths, err)
	}
	body, err := os.ReadFile(paths[0])
	if err != nil {
		t.Fatal(err)
	}
	env := decode[envelope](body)
	state := decode[audit](env.Data)
	if state.Version != "1.1.0" {
		t.Fatal("incompatible checkpoint version", state.Version)
	}
	state.Version = "unknown"
	env.Data = encode(state)
	env.Digest = hash(env.Data)
	if err := os.WriteFile(paths[0], encode(env), 0600); err != nil {
		t.Fatal(err)
	}
	if _, err := transact("plan", l.project, l.state, "demo", []byte("{}")); err == nil || !strings.Contains(err.Error(), "versão incompatível") {
		t.Fatal(err)
	}
}
