# Distribution and public discovery

[Install](installation.md) · [Compatibility](compatibility.md) · [Examples](capabilities.md) · [Version history](../CHANGELOG.md)

## GitHub and the skills CLI

[Skills.sh repository page](https://skills.sh/mourapessoa/security-audit-lauren) · [secure-code](https://skills.sh/mourapessoa/security-audit-lauren/secure-code) · [security-audit](https://skills.sh/mourapessoa/security-audit-lauren/security-audit)

The [catalog configuration](../skills.sh.json) groups the two skills by use case. The [Skills.sh configuration guide](https://skills.sh/docs/customize) describes how the directory reads this file from the default branch. Verify the repository page and the two detail pages separately from keyword search.

Both skills live in the public repository under `.agents/skills/`. Keep those directories canonical. A user who knows the source can install directly. A user searching by keyword depends on the directory index and the capabilities of their agent.

```sh
npx skills@1.12.2 add mourapessoa/Security-Audit-Lauren --list
npx skills@1.12.2 find security-audit --owner mourapessoa
npx skills@1.12.2 find secure-code --owner mourapessoa
```

The first command lists the contents of a known repository. The other two search the public directory. The [Skills.sh FAQ](https://skills.sh/docs/faq) describes how eligible installation activity contributes to discovery. Search ranking, indexing and implicit selection are controlled externally. Synthetic CI installations use a local source and disable CLI telemetry.

### Monitor adoption

Run `python3 -B tools/distribution_status.py` from the repository root to query public GitHub metadata and search Skills.sh by name and owner. This optional command contacts those two services. It has no account login, file input or background process. A result of `not-returned` means that this query did not find an exact owner/repository/skill match. `unavailable` indicates an error or a response format change. An absent count is unknown.

Compare snapshots by release. Stars and forks describe GitHub engagement. Catalog install counts, when available, describe installations. Record feedback from public [issues](https://github.com/mourapessoa/Security-Audit-Lauren/issues) separately. None of these metrics measures successful audits. Never include sensitive reports in feedback.

## Native Go distribution

See [Go installation and limits](go.md). This package is distributed separately from the plugin. The default branch hosts an offline Go source archive and native Windows and Linux amd64 builds with the matching skill instructions and checksums.

## Portable plugin

[Plugin ZIP](../dist/lauren-security-intelligence-1.2.3.zip) · [SHA-256](../dist/lauren-security-intelligence-1.2.3.zip.sha256) · [Manifest](../plugin/plugin.json)

The archive uses the [Agent Plugins format](https://developers.openai.com/plugins/build/plugins). It contains `plugin.json`, the icon and two directories under `skills/`. It has no MCP servers, hooks or login flow. The reusable package requires no network service. The optional audit CLI needs a compatible local runtime.

From the repository root, verify the archive with `python3 -B tools/validate_distribution.py`. To verify only a downloaded file, download both files and run `sha256sum -c lauren-security-intelligence-1.2.3.zip.sha256` from their directory. Compare the hash against a trusted checkout of the intended release.

### Public directory submission

The ZIP is ready for review by the publisher. A public listing requires a separate [OpenAI submission](https://developers.openai.com/plugins/deploy/submission). Select the verified publisher and project, check the display name and account permissions, upload the ZIP, address any validation findings and submit for review. Only publish an approved version. The manifest uses the public GitHub handle as the proposed developer name. Confirm the verified public identity before submission.

Suggested review checks for a human reviewer with a disposable project:

1. Ask `$secure-code` for a checklist before changing an order export. Expect guidance on authorization and output fields without an automatic change.
2. Run `python3 -B skills/security-audit/tests/demo.py` from the extracted package. Expect an original authorization mismatch, a separate retest and a final `VERIFIED` state.
3. Request an audit without authorized files. Expect a request for scope and a statement of limitations. No live probing should occur.
4. Supply a documented but unverified backup policy. Expect the operational control to remain unverified.

For maintenance and new releases, follow [Contributing](../CONTRIBUTING.md).
