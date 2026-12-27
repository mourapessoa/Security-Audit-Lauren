package lauren

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestWindowsLocalState(t *testing.T) {
	l := fresh(t)
	// An existing folder with inherited permissions must never be repurposed.
	inherited := t.TempDir()
	for _, state := range []string{inherited, strings.ToUpper(l.project), filepath.Join(strings.ToUpper(l.project), "private"), l.state + ":stream"} {
		if _, err := transact("init", l.project, state, "demo", encode(config())); err == nil {
			t.Fatalf("unsafe state accepted %q", state)
		}
	}
	if entries, err := os.ReadDir(l.project); err != nil || len(entries) != 0 {
		t.Fatal("project modified", err)
	}
	l.run("init", config(), false)
	// Inspect the same directory using a second handle, as another CLI would.
	dir, err := os.Open(l.state)
	if err != nil {
		t.Fatal(err)
	}
	defer dir.Close()
	func() {
		release := lockState(dir)
		defer release()
		if _, err := transact("plan", l.project, l.state, "demo", []byte("{}")); err == nil || !strings.Contains(err.Error(), "ocupado") {
			t.Fatal("concurrent use was not refused", err)
		}
	}()
	l.run("plan", nil, false)
	files, err := filepath.Glob(filepath.Join(l.state, "*.lauren.json"))
	if err != nil || len(files) != 1 {
		t.Fatal(files, err)
	}
	if err := os.Link(files[0], filepath.Join(l.state, "alias")); err != nil {
		t.Fatal(err)
	}
	l.run("history", nil, true)
}

func TestWindowsAuditPathAndResume(t *testing.T) {
	l := fresh(t)
	project := filepath.Join(l.project, "Exemplo de aplicação")
	fixtureFiles(t, project, map[string]string{"src/demo.go": "package demo\n"})
	args := []string{"audit", project, "--state", l.state, "--audit", "demo", "--format", "json"}
	var first, second, log strings.Builder
	if Run(args, nil, &first, &log) != 0 || Run(append(args, "--resume"), nil, &second, &log) != 0 || first.String() != second.String() {
		t.Fatal("resume", log.String())
	}
	if !strings.Contains(log.String(), "100%") || strings.Contains(log.String(), "▄█▄") {
		t.Fatal("invalid redirected display")
	}
}
