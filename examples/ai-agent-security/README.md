# Tool authorization

Review the decisions of a fictional agent. Its original decision permits an effect from an untrusted instruction without approval. The corrected decision refuses it. No external tool is invoked.

Run from the project root with Python 3.10+ on Linux.

```bash
python3 -B examples/run.py ai-agent-security
```

Inspect [the input and expected result](case.json). The runner uses a fresh temporary directory and the actual Planner for each scenario. Its output reports the fixture only. See [all examples](../../docs/capabilities.md).
