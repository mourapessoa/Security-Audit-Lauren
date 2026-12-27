package main

import (
	"encoding/json"
	"io"
	"os"
	"testing"
)

func TestMainExitAndStreams(t *testing.T) {
	oldArgs, stdout, stderr, exit := os.Args, os.Stdout, os.Stderr, exitProcess
	defer func() { os.Args, os.Stdout, os.Stderr, exitProcess = oldArgs, stdout, stderr, exit }()
	for _, tc := range []struct {
		args []string
		want int
	}{
		{[]string{"lauren", "version"}, 0},
		{[]string{"lauren", "plan", "--invalid"}, 2},
	} {
		output, err := os.CreateTemp(t.TempDir(), "stdout")
		if err != nil {
			t.Fatal(err)
		}
		defer output.Close()
		diagnostics, err := os.CreateTemp(t.TempDir(), "stderr")
		if err != nil {
			t.Fatal(err)
		}
		defer diagnostics.Close()
		status := -1
		os.Args, os.Stdout, os.Stderr = tc.args, output, diagnostics
		exitProcess = func(code int) { status = code }
		main()
		os.Stdout, os.Stderr = stdout, stderr
		if status != tc.want {
			t.Fatalf("exit %d, want %d", status, tc.want)
		}
		contents := func(f *os.File) []byte {
			if _, err := f.Seek(0, io.SeekStart); err != nil {
				t.Fatal(err)
			}
			data, err := io.ReadAll(f)
			if err != nil {
				t.Fatal(err)
			}
			return data
		}
		data, log := contents(output), contents(diagnostics)
		if status == 0 {
			var v struct{ Runtime string }
			if json.Unmarshal(data, &v) != nil || v.Runtime != "go" || len(log) > 0 {
				t.Fatal("invalid version output")
			}
		} else if len(data) > 0 || len(log) == 0 {
			t.Fatal("diagnostic must go only to stderr")
		}
	}
}
