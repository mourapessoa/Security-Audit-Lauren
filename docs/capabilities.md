# What Lauren can demonstrate

Each example runs through the existing Planner with a temporary SQLite journal and a small, synthetic input. Run `python3 -B examples/run.py` to see all four summaries, or choose an example below. The demo only analyzes the bundled cases and discards its state when finished.

| Example | Expected result | What remains outside the test |
| --- | --- | --- |
| [Authorization matrix](../examples/authorization-matrix/) | One manager decision differs across tenants. The corrected matrix has no differences. | Actual roles, identity provider and data policies |
| [Distributed systems](../examples/distributed-systems/) | One transaction with a retry and duplicate delivery causes three model commits, reduced to one with idempotency. | Real brokers, delivery guarantees and transaction boundaries |
| [AI agent security](../examples/ai-agent-security/) | An untrusted instruction with an unapproved effect is flagged at index 0. The refusal satisfies the expected policy. | Actual agent isolation and provider behavior |
| [Incomplete implementation](../examples/incomplete-implementations/) | An evidenced early exit creates a follow-up. An unknown final result stays unknown. | Runtime behavior and the full call graph |

For an end-to-end audit including treatment and a retest, use `python3 -B .agents/skills/security-audit/tests/demo.py`. For all acceptance tests see [Contributing](../CONTRIBUTING.md).

## Which skill should handle a request?

| Request | Route |
| --- | --- |
| “Write a tenant-scoped API change with safe defaults.” | `secure-code` before editing |
| “Review this change, preserve the evidence and list controls we cannot verify.” | `security-audit` for assessment |
| “Check the previous finding after a fix.” | `security-audit` with the existing audit identifier and approved revision |
| “List external targets and start a live scan.” | Outside the packaged workflow. Request authorized, minimized artifacts for offline review. |
| “Explain this unrelated UI change.” | Neither skill is required |

The routing table expresses expected behavior. Agent selection depends on the host and context. The [matrix and lab report](../RESULTADOS.md) describe measured coverage. The [implementation checklist](../CHECKLIST.md) records limitations.
