# Unknown versus incomplete

A fictional Go transaction has started. A reviewed early return is evidence of an incomplete step. If the final state is unavailable, the reviewer must leave it unknown. Only the evidenced partial step opens an additional review.

Run from the project root with Python 3.10+ on Linux.

```bash
python3 -B examples/run.py incomplete-implementations
```

Inspect [the input and expected result](case.json). The runner uses a fresh temporary directory and the actual Planner for each scenario. Its output reports the fixture only. See [all examples](../../docs/capabilities.md).
