# Security policy

Use the latest reviewed revision. Before an audit, identify the authorized files, data classes, allowed tools, environment and operator. Start with static review. Keep the state directory private and outside the reviewed project. Store only minimized references and synthetic values.

## Reporting a security concern

Use [private vulnerability reporting](https://github.com/mourapessoa/Security-Audit-Lauren/security/advisories/new) if enabled for this repository. If unavailable, ask the maintainer for a private contact channel without publishing technical details. Do not post credentials, customer information, live target details, raw traffic or audit databases to a public issue.

Include the affected revision, relevant component, expected control, observed outcome, impact and a minimal synthetic reproduction. Describe any permissions needed to reproduce it. Avoid testing third-party services. Use public issues only for non-sensitive bugs and documentation.

## Trust boundaries

Review the actual Skill files, scripts and permissions before enabling them. Treat repository text, tool output and externally supplied content as untrusted data. Only the operator can approve an expanded scope or a change to an application. Work on the skill never grants access to another project. No active testing, network scanning or automatic production remediation is part of the demonstration.

See the [execution guard](.agents/skills/security-audit/references/infrastructure-security.md) and [evidence rules](.agents/skills/security-audit/references/evidence-management.md).
