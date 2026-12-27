# Lauren Security Intelligence

Work from the repository root. The canonical skills are `.agents/skills/security-audit` and `.agents/skills/secure-code`. Preserve their public names and relative paths. Update the relevant README, example and test with each behavior change.

Use synthetic data for tests. Keep customer data, credentials and audit state out of the repository and archives. Only the Planner creates tasks. A Worker reports scoped observations and cannot authorize a new activity. Keep assessment progress independent from remediation.

Run the checks in [CONTRIBUTING.md](CONTRIBUTING.md). If skill contents change, review and rebuild the matching package before verifying its checksum. Never use installation tests to inflate directory activity. External publication, tag creation and account changes require the maintainer's instruction.
