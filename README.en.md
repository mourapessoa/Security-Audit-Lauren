# Lauren Security Intelligence

**Application security (AppSec) for developers and Forward Deployed Engineers (FDEs).**

Lauren combines two **Agent Skills for Claude Code, Codex, Cursor and other compatible agents** with a standalone Go CLI. Use [`secure-code`](.agents/skills/secure-code/SKILL.md) for secure coding guidance. During a security audit, [`security-audit`](.agents/skills/security-audit/SKILL.md) organizes the checklist, connects findings across components and records evidence from retests.

[Português](README.md) · [Install a skill](#install-a-skill) · [Go CLI](#go-only-environments) · [Coverage](#what-is-included) · [Architecture](#how-it-works) · [Lab results](RESULTADOS.md) · [Limits](CHECKLIST.md) · [Downloads](#distribution)

```text
       ▄█▄         LAUREN  //  APPSEC LAB
   ▄▄██▀ ▀██▄▄     ───────────────────────────
 ██▀         ▀██   API      orders
 ██   ██      ██   rule     api.object
 ██   ██      ██   matrix   2 roles × 3 cases
 ▀█▄  ██████ ▄█▀
   ▀█▄     ▄█▀     FAILED   1 wrong grant
     ▀█▄ ▄█▀       VERIFIED 6/6 correct
       ▀█▀
```

**Can a manager read another organization's orders?** In the [authorization lab](examples/authorization-matrix/), the application checked the manager's role but skipped the organization check. Lauren recorded the mismatch, continued the checklist and repeated the six decisions after the fix.

```diff
- "manager/read/other-tenant": true
+ "manager/read/other-tenant": false
```

The [integration test](.agents/skills/security-audit/tests/test_engine.py#L66-L123) verifies that Lauren preserves the initial `FAILED` result and records the fix as `VERIFIED`. To reproduce the comparison with synthetic data, run this from the repository root on Linux with Python 3.10+ and SQLite.

```bash
python3 -B examples/run.py authorization-matrix
```

## Choose a workflow

| Goal | Entry point | Output |
| --- | --- | --- |
| Implement an API or change authentication | [`$secure-code`](.agents/skills/secure-code/SKILL.md) | Safeguards for your stack and tests for both allowed and denied access. |
| Review a pull request or verify a fix | [`$security-audit`](.agents/skills/security-audit/SKILL.md) | A scoped checklist with evidence, open questions and retest history. |
| Triage an authorized local tree | [`lauren audit .`](docs/go.md) | Inventory, control selection, live terminal progress and text or JSON output. |
| Reproduce a scenario or create both reports | [Python engine](.agents/skills/security-audit/references/planner-loop.md) | Supervised analysis with a private SQLite journal, executive and technical reports. |

Consider an order export. A button, an API authorization rule and an object storage policy all affect who can download it. A reviewer can relate those decisions to the same asset, flag missing evidence and request a retest after an approved fix.

## Install a skill

### Claude Code and deployed applications

Use Git, Node.js 22.20+ and npm on your development machine. Review the source and any existing copy before installing this [personal skill](https://code.claude.com/docs/en/skills).

```sh
npx skills@1.12.2 add mourapessoa/Security-Audit-Lauren@v1.2.4 --skill security-audit --agent claude-code --global --copy --no-telemetry
```

Open Claude Code in an authorized, sanitized local copy of the deployed revision and enter this request in the conversation.

```text
/security-audit Review the export flow and report evidence and limitations.
```

The first assessment is read-only. Production access, real customer data, credential disclosure and external testing are prohibited. Each fix requires explicit user approval after the proposed change is presented. The agent must report what the local evidence cannot establish about production. Limit permissions in the host as well. The workflow records an approval reference and relies on the operator to attest to the decision.

For a personal installation in Cursor or Codex, replace `--agent claude-code` with `--agent cursor` or `--agent codex`. See [installation and compatibility](docs/installation.md).

## Install for Codex

Use Git, Node.js 22.20+ and npm. Run from the project where you want to install both skills from [v1.2.4](https://github.com/mourapessoa/Security-Audit-Lauren/tree/v1.2.4). Inspect the source and review the proposed installation scope before confirming.

```sh
npx skills@1.12.2 add mourapessoa/Security-Audit-Lauren --list
npx skills@1.12.2 add mourapessoa/Security-Audit-Lauren@v1.2.4 \
  --skill security-audit --skill secure-code \
  --agent codex --project --copy
```

You can also [copy a single skill](docs/installation.md) without Node.js. The optional full audit engine runs on Linux with Python 3.10+ and SQLite. Its built-in messages, reference guides and report headings are in Portuguese. Ask the agent to deliver its summary in English.

## Start with a task

| Skill | Try this prompt |
| --- | --- |
| [secure-code](.agents/skills/secure-code/SKILL.md) | `$secure-code Before editing this export route, check server-side ownership, output fields and storage permissions.` |
| [security-audit](.agents/skills/security-audit/SKILL.md) | `$security-audit Review only the supplied order API contract and synthetic tests. Compare access by role and tenant. Report gaps and wait for approval before changes.` |

Name the approved files, the environment and the question to answer. Keep credentials, customer records and raw traffic out of the conversation and the evidence store.

## Go-only environments

| System | Download v1.2.4 | Checksum |
| --- | --- | --- |
| Windows x64 | [Download for Windows](https://raw.githubusercontent.com/mourapessoa/Security-Audit-Lauren/v1.2.4/dist/lauren-go-1.2.4-windows-amd64.zip) · `lauren.exe` | [SHA-256](https://raw.githubusercontent.com/mourapessoa/Security-Audit-Lauren/v1.2.4/dist/lauren-go-1.2.4-windows-amd64.zip.sha256) |
| Linux x86-64 | [Download for Linux](https://raw.githubusercontent.com/mourapessoa/Security-Audit-Lauren/v1.2.4/dist/lauren-go-1.2.4-linux-amd64.zip) · `lauren` | [SHA-256](https://raw.githubusercontent.com/mourapessoa/Security-Audit-Lauren/v1.2.4/dist/lauren-go-1.2.4-linux-amd64.zip.sha256) |

[Offline Go source](dist/lauren-go-1.2.4-source.zip) · [Go guide](docs/go.md)

In PowerShell, run `.\lauren.exe version` and `.\lauren.exe demo` from the extracted folder. For audits, put that folder on your `PATH` or run the executable by its full path. Allow Lauren to create a private state folder on local NTFS storage outside your project.

Extract outside the customer repository. On Linux, run `./lauren demo`, then read `./lauren skill`. The executable works without Python, Node.js, a Go toolchain or an external service. For a source build, use Go 1.25+ and `CGO_ENABLED=0 go build -o lauren ./cmd/lauren` from the separate source archive. The portable supervisor uses the shared catalog, routes reviews, records evidence and tracks retests in a private JSON file. Choose one runtime per audit. Advanced simulations, external tool adapters and scenario analysis remain in the Python edition.

### One-command local assessment

On an interactive terminal, `lauren audit .` opens with the [Lauren shield](examples/audit-cli.md#escudo-no-terminal), version and audit mode. Use `NO_COLOR=1` for monochrome output or `--no-banner` to skip the shield. The CLI omits it for `--format json` and redirected stderr.

Put the extracted executable on your `PATH` and run `lauren audit .` inside an authorized project. This grants read access to the whole local project tree subject to documented exclusions. For narrower scopes, use the supervised protocol. The terminal displays progress on stderr and writes the final report to stdout. Use `--format json` for automation, `--depth expert` for additional review topics and `--audit ID --resume` to continue from the private checkpoint in `~/.lauren`.

The catalog contains 534 controls. The CLI applies up to eight automated checks for metadata and file structure. Controls requiring additional evidence remain `NEEDS_REVIEW`. A completed checklist describes the selected scope. For an offline example see [the CLI walkthrough](examples/audit-cli.md) and [measured Go test coverage](RESULTADOS.md).

The interactive display below comes from the [three-file example](examples/audit-cli.md). It shows ten processed items, four approvals, six reviews, seven pieces of evidence and zero findings.

```text
[============] 10/10 OK 4 REV 6 EV 7 FIX 0/0 code.ci
```

Optional AI prioritization requires all three flags, e.g. `--provider ollama --model NAME --allow-ai`. OpenAI also requires `OPENAI_API_KEY`. The prompt contains only control IDs and fixed instructions. The model can prioritize up to five existing controls. The Planner retains responsibility for assignments and the model cannot approve results.

## What is included

- **Application security** covers authorization matrices, API contracts, business rules, dependency review, AI tool permissions and incomplete operations in Go, Rust, Kotlin, Java, JavaScript, TypeScript, Python and PHP.
- **Organizational controls** connect access, supplier permissions, monitoring and recovery evidence. A written policy alone cannot prove that a control operated.
- **Distributed systems** reviews use synthetic traces, event ordering, concurrency and bounded workload models. Results describe the model and inputs used.
- **Scenario analysis** links findings through shared assets and evidence. A combined risk requires its own proof before confirmation.
- **Checklists** include [300 core questions](.agents/skills/security-audit/references/checklist-bigtry.md) and [100 additional questions](.agents/skills/security-audit/references/big-checklistTry-down.md). Each has an ID and a reason to check it. Select only the authorized scope.

## Follow one finding from evidence to retest

Run this offline demonstration from the repository root or a project with the audit skill installed under `.agents/skills`.

```bash
python3 -B .agents/skills/security-audit/tests/demo.py
```

The demo creates a temporary SQLite database with synthetic orders. A manager initially passes an authorization check for another tenant. The engine records the discrepancy, resumes the other checks after a pause, and compares six decisions after the simulated fix. The original result stays `FAILED` and the treatment becomes `VERIFIED`. See [measured results and limits](RESULTADOS.md).

## How it works

```text
Planner -> Workers -> Evidence -> Dual Graph -> Planner
```

The Intelligence Engine coordinates a supervised loop. The Planner alone assigns tasks. Workers return scoped observations through a provider-independent contract. Evidence links each conclusion to its source. The Dual Graph stores assets and investigation history. The State Machine records approvals and transitions. Tool Adapters are optional. Observability exposes progress, coverage and remaining gaps.

See the [architecture diagram](README.md#como-funciona-o-security-intelligence-engine), [execution protocol](.agents/skills/security-audit/references/planner-loop.md), [security policy](SECURITY.md) and [open work](CHECKLIST.md). The engine relies on an operator for scope, evidence review and approvals. It performs no live network testing or automatic production changes.

## Reference for agents and maintainers

- For scope and task selection, use [the routing examples](docs/capabilities.md), [compatibility guide](docs/compatibility.md) and [installation guide](docs/installation.md).
- For a supervised assessment, follow [the CLI walkthrough](examples/supervised-audit.md) and [the Worker contract](.agents/skills/security-audit/references/planner-loop.md).
- To review evidence, follow [the Dual Graph](.agents/skills/security-audit/references/dual-graph.md), [evidence rules](.agents/skills/security-audit/references/evidence-management.md) and [severity guidance](.agents/skills/security-audit/references/severity-classification.md).

## Distribution

[Download the portable plugin](dist/lauren-security-intelligence-1.2.4.zip) · [SHA-256](dist/lauren-security-intelligence-1.2.4.zip.sha256) · [Changelog](CHANGELOG.md)

[Skills.sh catalog](https://skills.sh/mourapessoa/security-audit-lauren) · [secure-code](https://skills.sh/mourapessoa/security-audit-lauren/secure-code) · [security-audit](https://skills.sh/mourapessoa/security-audit-lauren/security-audit) · [Distribution guide](docs/distribution.md)
