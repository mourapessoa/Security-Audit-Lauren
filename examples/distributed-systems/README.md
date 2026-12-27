# Idempotency during redelivery

Follow one synthetic transaction through a timeout and a duplicate delivery. Compare the same trace with idempotency disabled and enabled. The local model should reduce three commits to one.

Run from the project root with Python 3.10+ on Linux.

```bash
python3 -B examples/run.py distributed-systems
```

Inspect [the input and expected result](case.json). The runner uses a fresh temporary directory and the actual Planner for each scenario. Its output reports the fixture only. See [all examples](../../docs/capabilities.md).
