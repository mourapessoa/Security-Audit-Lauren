"""Small, offline demonstrations using only the four bundled fixtures."""
import argparse
from pathlib import Path
import json
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / ".agents/skills/security-audit/tests"))
from lab import ASSET, INIT, call, addr, observed, response

NAMES = ("authorization-matrix", "distributed-systems", "ai-agent-security", "incomplete-implementations")


def start(root, case):
    asset = dict(ASSET, checks=[case["check"]], files=[case["file"]] if "file" in case else [])
    call(root, "init", {**INIT, "assets": [asset]})
    return call(root, "plan")


def step(case, facts):
    with TemporaryDirectory() as temp:
        root = Path(temp)
        task = start(root, case)
        evidence = dict(observed("Synthetic transaction trace."), kind="code", artifact=case["file"] + ":48")
        item = dict(file=case["file"], topic=case["topic"], progress=facts, evidence=0,
                    observed="Early return." if facts["finished"] is False else "No final trace.")
        call(root, "submit", response(task, "needs-validation", evidence=[evidence], completion={"steps": [item]}))
        row = call(root, "history", {"kind": "Completion"})[0]
        return row["data"]["steps"][0]["state"], call(root, "checklist")["total"]


def demonstrate(name):
    case = json.loads((HERE / name / "case.json").read_text(encoding="utf-8"))
    if "progress" in case:
        before = step(case, case["progress"])
        after = step(case, {**case["progress"], **case["comparison"]})
        if [before[0], after[0]] != case["expected"] or (before[1], after[1]) != (2, 1):
            raise ValueError("Unexpected review routing")
        return {"states": [before[0], after[0]], "items": [before[1], after[1]]}
    with TemporaryDirectory() as temp:
        root = Path(temp)
        task = start(root, case)
        key, op = ("model", "simulate") if "model" in case else ("sample", "verify")
        original = case[key]
        updated = {**original, **case["corrected"]}
        first, second = [call(root, op, {**addr(task), key: data}) for data in (original, updated)]
        if (first["violations"] != case["expected"] or second["violations"]
                or first.get("missing") or second.get("missing")):
            raise ValueError("Unexpected contract result")
        result = {"before": first["violations"], "after": second["violations"]}
        if op == "simulate":
            result["commits"] = [first["commits"], second["commits"]]
            if result["commits"] != [3, 1]:
                raise ValueError("Unexpected commit count")
        return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("case", nargs="?", choices=(*NAMES, "all"), default="all")
    chosen = cli.parse_args().case
    for name in (NAMES if chosen == "all" else (chosen,)):
        print(json.dumps({"case": name, "environment": "synthetic", **demonstrate(name)}))
