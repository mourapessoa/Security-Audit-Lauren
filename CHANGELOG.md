# Changelog

## 1.2.4

- Apply the six read-only audit safeguards in the portable skills and forward the same `review_policy` to supervised Python and Go Workers.
- Block external testing in the Python gate. Require a separate approval reference per correction in both runtimes. A reference records an operator decision and cannot authenticate it.
- Document Claude Code, Codex and Cursor. Check installs in isolated profiles, validate relative links inside each skill and run the synthetic demo from each installed copy.

## 1.2.3

- Add a Windows x64 ZIP with `lauren.exe`, the Go Skill and a separate SHA-256 checksum. Keep Linux x86-64 available and include both platforms in the offline source archive.
- Use Windows access controls for private checkpoints, exclusive locking for concurrent use and a console mode that supports the Lauren shield.
- Add native Windows checks for the packaged CLI, synthetic assessments, resume, file boundaries and private state.

## 1.2.2

- Embed the Lauren shield in the Go executable. Interactive text audits show the CLI version and distinguish a new audit from a resumed one.
- Honor `NO_COLOR` and add `--no-banner`. Keep the shield off stdout, JSON runs, redirected diagnostics and dumb terminals.
- Preserve the existing checkpoint format. Resume an audit with the version that started it.

## 1.2.1

- Revalidate the complete list of relative files inside the Python adapter before any copy. Use directory descriptors for both ends and create private files exclusively.
- Add regression tests for rejected paths, existing destinations, links and private copies.
- Clarify how to handle credential metadata, advisory text and generated regression artifacts. The Go command retains its 1.2.0 behavior. Resume each run with its original version.

## 1.2.0

- Run `lauren audit PATH` to inventory an authorized local tree, select controls, display live progress and produce a text or JSON report with private checkpoints.
- Add eight narrow metadata checks to the shared catalog. Mark controls requiring additional evidence for review.
- Add optional OpenAI and Ollama prioritization with explicit consent, restricted control IDs and offline fallback. Validate HTTP contracts using simulated responses.
- Keep the existing supervised protocol and checkpoint format. See the [CLI example](examples/audit-cli.md).

## 1.1.1

- Extend Go tests across the supervisor and CLI. Exercise catalog errors, state recovery, organizational evidence, review limits, linked findings and remediation.
- Check statement coverage for every Go package in CI and include the CLI tests in the offline source archive.
- Preserve the 1.1.0 checkpoint format across this patch.

## 1.1.0

- Add a standalone Go supervisor, a Go-only Skill and an offline source distribution for Linux. Keep all state outside the reviewed repository.
- Share language profiles, control catalogs, Worker routing and task transitions between runtimes. Add Python, JavaScript, TypeScript and PHP routing.
- Validate catalog parity, a common review round, metadata opt-in, supervised planning, pause, recovery and separate remediation. See the [Go guide](docs/go.md) for the supported subset.

## 1.0.0

First versioned distribution of Lauren Security Intelligence.

- Two independent skills with English and Portuguese discovery metadata, prompt suggestions and installation guidance.
- Supervised evidence workflow with a persistent checklist, finding review, retest history, coverage and read-only replay.
- 300 primary and 100 complementary questions, plus scoped completion reviews in Go, Rust, Kotlin and Java.
- Four offline examples, a complete order authorization demonstration and bounded workload measurements.
- Portable skills-only plugin archive, integrity checksum and continuous checks for packaging and installation.

This version describes the distribution format and tested workflow. Multi-host execution, production testing, autonomous remediation and live service integrations remain outside the demonstrated capabilities. See [known limits](CHECKLIST.md) and [compatibility](docs/compatibility.md).
