"""KitSpec. Cada teste tem definição persistida e resultado independente da correção."""
from collections import Counter
from functools import lru_cache
from pathlib import Path

from memory import require
from organization import CATEGORIES, ORG_KINDS
from distributed import KINDS
from workers import DOMAINS, allowed_tools

OUTCOMES = {"approved": "PASSED", "issue": "FAILED", "blocked": "BLOCKED",
            "needs-validation": "NEEDS_REVIEW", "not-applicable": "NOT_APPLICABLE"}
SEVERITIES = ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFORMATIONAL"]
DEFAULTS = {
    **ORG_KINDS, **KINDS,
    "api": ("api", "auth"), "endpoint": ("api", "auth"), "application": ("code", "web", "auth", "privacy"),
    "cloud": ("cloud",), "device": ("iot",), "infrastructure": ("infra",),
    "domain": ("osint",), "subdomain": ("osint",), "ip": ("network",), "port": ("network",),
    "service": ("network",), "dependency": ("dependencies",), "technology": ("dependencies",),
    "version": ("dependencies",),
}


@lru_cache(maxsize=1)
def catalog():
    """Uma única fonte para a lista de controles exibida e a executada."""
    path = Path(__file__).resolve().parents[1] / "references" / "vulnerability-checklist.md"
    controls = {}
    sources = [path, path.with_name("organizational-security.md"), path.with_name("distributed-security.md")]
    for line in (line for source in sources for line in source.read_text(encoding="utf-8").splitlines()):
        if not line.startswith("| `"):
            continue
        code, title, description, expected = (cell.strip() for cell in line.strip("|").split("|"))
        code = code.strip("`")
        require(code not in controls and code.partition(".")[0] in DOMAINS, "Catálogo de controles inconsistente.")
        controls[code] = {"title": title, "description": description, "expected_result": expected}
    require(controls, "Catálogo vazio.")
    return controls


def expand(kind, checks):
    if checks is None:
        checks = list(DEFAULTS[kind])
    require(isinstance(checks, list) and 0 < len(checks) <= 128, "Indique os controles aplicáveis.")
    selected = []
    for check in checks:
        require(isinstance(check, str), "Use um ID de controle ou categoria.")
        if check in DOMAINS:
            selected.extend(c for c in catalog() if c.startswith(check + "."))
        else:
            require(check in catalog(), "Controle desconhecido. Consulte o checklist.")
            selected.append(check)
    require(selected, "Sem itens para o escopo.")
    return list(dict.fromkeys(selected))


def specification(asset, check):
    category = check.partition(".")[0]
    spec = catalog()[check]
    return dict(spec, check=check, category=category, asset=asset["key"], depth=asset["depth"],
                front="organizational" if category in CATEGORIES else "technical",
                scope={"kind": asset["kind"], "identity": asset["identity"], "files": asset["files"]},
                objective="Verificar se " + spec["expected_result"][0].lower() + spec["expected_result"][1:],
                preconditions=["Escopo confirmado", "Artefato revisável e minimizado"],
                test_method="Revisão estática de artefato autorizado",
                tool_requirements=allowed_tools(category, asset, ""), actual_result=None, status="PENDING",
                severity=None, finding_ids=[], evidence_ids=[], notes="", next_action="Aguardar seleção do Planner.")


def checklist(rows):
    tests = {}
    running = {}
    for event in rows:
        data = event["data"]
        if event["kind"] == "Test":
            tests[event["id"]] = dict(data, test_id=event["id"], audit_id=event["audit"], affected_assets=[event["asset"]],
                                      confidence=None, execution_history=[])
        elif event["kind"] == "Task" and data["purpose"] == "assessment":
            item = tests[data["test_id"]]
            item.update(status="IN_PROGRESS", next_action="Aguardar retorno de " + event["worker"])
            running[event["id"]] = item
        elif event["kind"] == "TaskState" and event["task"] in running:
            running[event["task"]]["execution_history"].append({"task": event["task"], "time": event["stamp"], **data})
        elif event["kind"] == "Retry":
            tests[event["parent"]].update(status="PENDING", next_action="Replanejar tentativa autorizada.")
        elif event["kind"] == "Result" and event["task"] in running:
            item = running[event["task"]]
            item.update(status=OUTCOMES[data["outcome"]], actual_result=data["summary"],
                        confidence=data["confidence"], notes=data["limitation"], next_action=data["recommendation"],
                        control_state=data.get("control_state"), sample=data.get("sample"),
                        evidence_ids=data["evidence"], finding_ids=data["findings"], severity=data["severity"])
        elif event["kind"] == "Blocked":
            tests[event["parent"]].update(status="BLOCKED", notes=data["reason"],
                                          next_action="Revisar a restrição com o operador.")
    # O resultado de um subteste pode deixar a conclusão do pai em aberto.
    for item in reversed(list(tests.values())):
        if item.get("origin_test_id"):
            parent = tests[item["origin_test_id"]]
            if parent["status"] == "PASSED" and item["status"] not in ("PASSED", "NOT_APPLICABLE"):
                parent.update(status="NEEDS_REVIEW", next_action="Consultar subteste " + item["test_id"])
    return tests


def progress(rows):
    items = checklist(rows)
    counts = Counter(t["status"] for t in items.values())
    categories = {}
    for t in items.values():
        categories.setdefault(t["category"], []).append(t["test_id"])
    return {"total": len(items), "reviewed": counts["PASSED"] + counts["FAILED"],
            "processed": len(items) - counts["PENDING"] - counts["IN_PROGRESS"],
            "applicable": len(items) - counts["NOT_APPLICABLE"],
            "counts": {s: counts[s] for s in ("PENDING", "IN_PROGRESS", *OUTCOMES.values())},
            "categories": categories, "tests": items}
