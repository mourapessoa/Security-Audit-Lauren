# Contributing to Lauren

Keep the two canonical skill directories in `.agents/skills`. Write narrow changes with a synthetic example and the expected result. Give each control a stable identifier, its scope and a reason to review it. Use the [security policy](SECURITY.md) for sensitive reports.

## Local validation

Run the following from a fresh checkout on Linux with Python 3.10+, SQLite, Git and Bash. The example and engine tests use isolated temporary directories.

```bash
python3 -B examples/run.py
python3 -B -m unittest discover -s .agents/skills/security-audit/tests -v
python3 -B tools/validate_distribution.py
```

The separate installation test requires Node.js 22.20+, npm, `diff` and registry access for the pinned skills CLI.

```bash
bash tools/test-installation.sh
```

The test installs from this checkout in an isolated Codex project and temporary personal profiles for Claude Code, Codex and Cursor. CLI telemetry is disabled during synthetic installation tests. The comparison includes every file under `.agents/skills`. Use a clean tree without caches or unrelated skills.

## Updating the distribution

1. Review the content, relative links and safety boundaries of both skills. Keep the English and Portuguese entry points consistent.
2. Stage new skill files before packaging. The builder takes the file list from Git and reads those files from the working tree. Check the diff before publishing.
3. For a new release, increment `plugin/plugin.json`, update the release links and add a changelog entry. Run `python3 -B tools/build_plugin.py` and inspect the resulting ZIP and checksum. Remove obsolete generated files only when intentionally retiring that version from the current tree.
4. Repeat all validations and confirm that the release tag identifies the same tested commit. Treat published tags as immutable.

The builder includes the plugin manifest, the icon and the two reviewed skill trees. The [distribution guide](docs/distribution.md) explains public listing, validation and the boundary between a Git tag and a directory submission.

## Go runtime

Use Linux and Go 1.25+ to run `go vet ./...` and `go test -count=1 -cover ./...`. CI checks the unrounded coverage profile across all Go packages. Add assertions for each new behavior, including failure paths. Run `go test -race ./...` when a suitable C toolchain is available. No module dependencies are needed. The release job uses Go 1.26.12 for reproducibility. Update `version` in `engine.go` together with the plugin version and documentation. Change `stateVersion` in `storage.go` only when the checkpoint format changes. From the repository root run `python3 -B tools/build_go.py`, then `python3 -B tools/build_go.py --check`. This maintainer tool verifies the catalog and compares a supervised round with Python. It builds the executable inside a clean copy of the Go-only archive.

The Go builder cross-compiles the Windows x64 ZIP from the same offline source archive. Run `GOOS=windows GOARCH=amd64 CGO_ENABLED=0 go vet ./...` on Linux. The Windows job of `Validate Go runtime` runs the Go suite and the packaged `lauren.exe` on a native Windows runner. Check both jobs before tagging a release. Keep platform-specific permissions, locking and console code in the platform files.
