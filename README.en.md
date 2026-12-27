# Lauren Security Intelligence

[Português](README.md) · [Install](docs/installation.md) · [Compatibility](docs/compatibility.md) · [Lab results](RESULTADOS.md) · [Examples](docs/capabilities.md) · [Plugin and distribution](docs/distribution.md)

Two Agent Skills for developers and Forward Deployed Engineers (FDEs) who build and review software in customer environments. Use **secure-code** when making a change. Use **security-audit** to follow a control across layers, record the evidence and verify a fix.

In the [illustrated lab example (Portuguese)](docs/assets/agente-lauren-fde.png), a manager could read another organization's orders. The FDE uses **security-audit** to record the incorrect decision and repeat all [six authorization checks](examples/authorization-matrix/) after the fix. The [automated test](.agents/skills/security-audit/tests/test_engine.py#L66-L123) verifies that the audit history preserves the original failure and the successful retest.

Consider an order export. A button, an API authorization rule and an object storage policy all affect who can download it. Lauren helps a reviewer connect those decisions, mark missing evidence and keep the initial review separate from remediation.

[Download the portable plugin](dist/lauren-security-intelligence-1.2.1.zip) · [SHA-256](dist/lauren-security-intelligence-1.2.1.zip.sha256) · [Changelog](CHANGELOG.md)

[Skills.sh catalog](https://skills.sh/mourapessoa/security-audit-lauren) · [secure-code](https://skills.sh/mourapessoa/security-audit-lauren/secure-code) · [security-audit](https://skills.sh/mourapessoa/security-audit-lauren/security-audit)

## Go-only environments

[Linux x86-64 binary and Skill](dist/lauren-go-1.2.1-linux-amd64.zip) · [SHA-256](dist/lauren-go-1.2.1-linux-amd64.zip.sha256) · [Offline Go source](dist/lauren-go-1.2.1-source.zip) · [Go guide](docs/go.md)

Extract outside the customer repository. Run `./lauren demo`, then read `./lauren skill`. The executable works without Python, Node.js, a Go toolchain or an external service. For a source build, use Go 1.25+ and `CGO_ENABLED=0 go build -o lauren ./cmd/lauren` from the separate source archive. The portable supervisor uses the shared catalog, routes reviews, records evidence and tracks retests in a private JSON file. Choose one runtime per audit. Advanced simulations, external tool adapters and scenario analysis remain in the Python edition.

### One-command local assessment

Put the extracted executable on your `PATH` and run `lauren audit .` inside an authorized project. This grants read access to the whole local project tree subject to documented exclusions. For narrower scopes, use the supervised protocol. The terminal displays progress on stderr and writes the final report to stdout. Use `--format json` for automation, `--depth expert` for additional review topics and `--audit ID --resume` to continue from the private checkpoint in `~/.lauren`.

Eight local checks verify specific metadata and file structure where applicable. Controls requiring additional evidence remain `NEEDS_REVIEW`. A completed checklist describes the selected scope. For an offline example see [the CLI walkthrough](examples/audit-cli.md) and [measured Go test coverage](RESULTADOS.md).

Optional AI prioritization requires all three flags, e.g. `--provider ollama --model NAME --allow-ai`. OpenAI also requires `OPENAI_API_KEY`. Only control IDs and fixed instructions enter the prompt. The model can reorder selected controls and has no authority to add tasks or approve results.

## Install for Codex

Use Git, Node.js 22.20+ and npm. Run from the project where you want to install both skills from [v1.2.1](https://github.com/mourapessoa/Security-Audit-Lauren/tree/v1.2.1). Inspect the source and review the proposed installation scope before confirming.

```sh
npx skills@1.12.2 add mourapessoa/Security-Audit-Lauren --list
npx skills@1.12.2 add mourapessoa/Security-Audit-Lauren@v1.2.1 --skill security-audit --skill secure-code --agent codex --project --copy
```

You can also [copy a single skill](docs/installation.md) without Node.js. The optional full audit engine runs on Linux with Python 3.10+ and SQLite. Its built-in messages, reference guides and report headings are in Portuguese. Ask the agent to deliver its summary in English.

## Start with a task

| Skill | Try this prompt |
| --- | --- |
| [secure-code](.agents/skills/secure-code/SKILL.md) | `$secure-code Before editing this export route, check server-side ownership, output fields and storage permissions.` |
| [security-audit](.agents/skills/security-audit/SKILL.md) | `$security-audit Review only the supplied order API contract and synthetic tests. Compare access by role and tenant. Report gaps and wait for approval before changes.` |

Name the approved files, the environment and the question to answer. Keep credentials, customer records and raw traffic out of the conversation and the evidence store.

## What is included

- **Application security** covers authorization matrices, API contracts, business rules, dependency review, AI tool permissions and incomplete operations in Go, Rust, Kotlin, Java, JavaScript, TypeScript, Python and PHP.
- **Organizational controls** connect access, supplier permissions, monitoring and recovery evidence. A written policy alone cannot prove that a control operated.
- **Distributed systems** uses synthetic traces, event ordering, concurrency and bounded workload models. Results describe the model and inputs used.
- **Checklists** include [300 core questions](.agents/skills/security-audit/references/checklist-bigtry.md) and [100 additional questions](.agents/skills/security-audit/references/big-checklistTry-down.md). Each has an ID and a reason to check it. Select only the authorized scope.

## Follow one finding from evidence to retest

Run this offline demonstration from the repository root or a project with the audit skill installed under `.agents/skills`.

```bash
python3 -B .agents/skills/security-audit/tests/demo.py
```

The demo creates a temporary SQLite database with synthetic orders. A manager initially passes an authorization check for another tenant. The engine records the discrepancy, resumes the other checks after a pause, and compares six decisions after the simulated fix. The original result stays `FAILED` and the treatment becomes `VERIFIED`. See [measured results and limits](RESULTADOS.md).

## How it works

The Intelligence Engine coordinates a supervised loop. The Planner alone assigns tasks. Workers return scoped observations through a provider-independent contract. Evidence links each conclusion to its source. The Dual Graph stores assets and investigation history. The State Machine records approvals and transitions. Tool Adapters are optional. Observability exposes progress, coverage and remaining gaps.

See the [architecture diagram](README.md#como-funciona-o-security-intelligence-engine), [execution protocol](.agents/skills/security-audit/references/planner-loop.md), [security policy](SECURITY.md) and [open work](CHECKLIST.md). The engine relies on an operator for scope, evidence review and approvals. It performs no live network testing or automatic production changes.
