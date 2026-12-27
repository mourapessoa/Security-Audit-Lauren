# Authorization across tenants

Compare the decisions for two roles and three relationships. The second sample changes only the manager decision for the other tenant. This proves that the comparator detects a policy mismatch in the fixture.

Run from the project root with Python 3.10+ on Linux.

```bash
python3 -B examples/run.py authorization-matrix
```

Inspect [the input and expected result](case.json). The runner uses a fresh temporary directory and the actual Planner for each scenario. Its output reports the fixture only. See [all examples](../../docs/capabilities.md).
