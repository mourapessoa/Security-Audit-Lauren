# Install Lauren Security Intelligence

[Português](../README.md#instalação-rápida) · [English](../README.en.md) · [Compatibility](compatibility.md)

## Go-only path

For environments that disallow Python and Node.js, use the [Go distribution](go.md). The standalone package includes a dedicated `SKILL.md` and a native executable for [Windows x64](go.md#windows-x64) (`lauren.exe`) or Linux x86-64 (`lauren`). Put the extracted directory on your `PATH` and try `lauren demo`. For an authorized local tree use `lauren audit .`. Installing the Skills via npm below only installs the Skill files.

## Choose the scope

Use a clean project directory or review any existing skills with the same names before installing. Choose `security-audit` for a supervised audit and `secure-code` for guardrails while writing code. Either works independently. Inspect the [published source](https://github.com/mourapessoa/Security-Audit-Lauren/tree/main/.agents/skills) first.

## Personal installation across agents

For a deployed application, work on an authorized, sanitized local copy with production credentials, customer records and live integrations removed. Use Git, Node.js 22.20+ and npm on the developer workstation. A personal installation keeps the application tree untouched. Inspect existing skills with the same name before installing.

```sh
npx skills@1.12.2 add mourapessoa/Security-Audit-Lauren@v1.2.4 --skill security-audit --agent claude-code --global --copy --no-telemetry
```

| Client | Installer option | Start a review |
| --- | --- | --- |
| [Claude Code](https://code.claude.com/docs/en/skills) | `--agent claude-code` | Enter `/security-audit Review the local changes` in the conversation. |
| [Codex](https://developers.openai.com/codex/skills/) | `--agent codex` | Enter `$security-audit Review the local changes`. |
| Cursor | `--agent cursor` | Ask the agent to use `security-audit` and confirm it loaded the skill. |

The installer writes Claude Code personal skills to `~/.claude/skills/` and uses `~/.agents/skills/` for the other two targets in this test. The same [Agent Skills](https://agentskills.io/specification) folder also works as a portable instruction set. For other hosts, check the [installer targets](https://github.com/vercel-labs/skills) or copy the complete directory into the client's supported location. Invocation syntax and tool permissions depend on the client. The OpenAI interface file is optional for other clients. No Codex login or Lauren binary is needed for a manual review.

The first review is read-only, with no production interaction, real customer data, credential disclosure or external testing. Present the findings and wait for separate explicit approval of each fix. Agents receiving a delegated task must keep its `review_policy`. Use the host's own permission controls to enforce isolation.

## With the skills CLI

Use Git, Node.js 22.20 or newer and npm with `npx`. List available skills, then choose one installation command. This example uses project scope, a copy instead of a symlink and a fixed CLI version. The installer can create a lock file in the receiving project.

```sh
npx skills@1.12.2 add mourapessoa/Security-Audit-Lauren --list
npx skills@1.12.2 add mourapessoa/Security-Audit-Lauren@v1.2.4 --skill security-audit --agent codex --project --copy
```

To install both in the current project, run the following command instead of the single-skill installation.

```sh
npx skills@1.12.2 add mourapessoa/Security-Audit-Lauren@v1.2.4 --skill security-audit --skill secure-code --agent codex --project --copy
```

The installation commands select the published `v1.2.4` tag. For a different revision, replace `v1.2.4` with a reviewed full commit SHA or another published tag. Pinning the CLI alone does not pin the source. Refer to the [skills CLI reference](https://github.com/vercel-labs/skills/blob/main/docs/commands.md) for other agents and the [telemetry documentation](https://github.com/vercel-labs/skills/blob/main/docs/troubleshooting.md#telemetry) before using the CLI.

## Without Node.js

For a manual installation, copy the complete [security-audit](../.agents/skills/security-audit/) or [secure-code](../.agents/skills/secure-code/) folder into the chosen skills directory. For project installations use `.claude/skills/` in Claude Code or `.agents/skills/` in Codex. Keep references, tests, scripts and the YAML metadata together. Do not merge over customized files without comparing them first. See [OpenAI skill discovery](https://developers.openai.com/codex/skills/).

## Confirm the installation

Open the local copy and invoke the installed skill using the syntax for your client. If it is absent, check the active project, installed paths, duplicate names and agent settings. Restart the agent if necessary. For a Codex project installation, run this local fixture from the project root. For a personal Claude Code installation replace `.agents/skills` with `~/.claude/skills`.

```bash
python3 -B .agents/skills/security-audit/tests/demo.py
```

Look for `"environment": "synthetic"`, one original authorization mismatch and a `VERIFIED` treatment after the retest. This exercises a temporary lab and touches no application files. It does not grant permission to review the host project.

## Updates and removal

Review the new source and compare versions before updating. Use the [CLI commands](https://github.com/vercel-labs/skills/blob/main/docs/commands.md) to inspect and remove CLI-managed skills at the same scope. For a manual installation, remove only the copied folder after checking for local edits. Audit databases are managed separately and must follow the owner's retention rules.
