# Install Lauren Security Intelligence

[Português](../README.md#instalação-rápida) · [English](../README.en.md) · [Compatibility](compatibility.md)

## Go-only path

For environments that disallow Python and Node.js, use the [Go distribution](go.md). The standalone package includes a dedicated `SKILL.md` and a native executable for [Windows x64](go.md#windows-x64) (`lauren.exe`) or Linux x86-64 (`lauren`). Put the extracted directory on your `PATH` and try `lauren demo`. For an authorized local tree use `lauren audit .`. Installing the Skills via npm below only installs the Skill files.

## Choose the scope

Use a clean project directory or review any existing skills with the same names before installing. Choose `security-audit` for a supervised audit and `secure-code` for guardrails while writing code. Either works independently. Inspect the [published source](https://github.com/mourapessoa/Security-Audit-Lauren/tree/main/.agents/skills) first.

## With the skills CLI

Use Git, Node.js 22.20 or newer and npm with `npx`. List available skills, then choose one installation command. This example uses project scope, a copy instead of a symlink and a fixed CLI version. The installer can create a lock file in the receiving project.

```sh
npx skills@1.12.2 add mourapessoa/Security-Audit-Lauren --list
npx skills@1.12.2 add mourapessoa/Security-Audit-Lauren@v1.2.3 --skill security-audit --agent codex --project --copy
```

To install both in the current project, run the following command instead of the single-skill installation.

```sh
npx skills@1.12.2 add mourapessoa/Security-Audit-Lauren@v1.2.3 --skill security-audit --skill secure-code --agent codex --project --copy
```

The installation commands select the published `v1.2.3` tag. For a different revision, replace `v1.2.3` with a reviewed full commit SHA or another published tag. Pinning the CLI alone does not pin the source. Refer to the [skills CLI reference](https://github.com/vercel-labs/skills/blob/main/docs/commands.md) for other agents and the [telemetry documentation](https://github.com/vercel-labs/skills/blob/main/docs/troubleshooting.md#telemetry) before using the CLI.

## Without Node.js

Copy the complete [security-audit](../.agents/skills/security-audit/) and/or [secure-code](../.agents/skills/secure-code/) directory into the target repository's `.agents/skills/`. Keep references, tests, scripts and the YAML metadata together. Do not merge over customized files without comparing them first. See [OpenAI skill discovery](https://developers.openai.com/codex/skills/).

## Confirm the installation

Open the project and invoke `$secure-code` or `$security-audit` by name. If it is absent, check the active project, installed paths, duplicate names and agent settings. Restart the agent if necessary. With the audit skill installed, run this local fixture from the project root.

```bash
python3 -B .agents/skills/security-audit/tests/demo.py
```

Look for `"environment": "synthetic"`, one original authorization mismatch and a `VERIFIED` treatment after the retest. This exercises a temporary lab and touches no application files. It does not grant permission to review the host project.

## Updates and removal

Review the new source and compare versions before updating. Use the [CLI commands](https://github.com/vercel-labs/skills/blob/main/docs/commands.md) to inspect and remove CLI-managed skills at the same scope. For a manual installation, remove only the copied folder after checking for local edits. Audit databases are managed separately and must follow the owner's retention rules.
