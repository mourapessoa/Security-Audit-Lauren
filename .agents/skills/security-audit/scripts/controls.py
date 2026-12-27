"""Comparadores puros para matrizes, contratos entre camadas e invariantes de negócio."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Lock

from contracts import CONTRACTS, check_contract
from memory import integer, one, require, short

LAYERS = ("frontend", "gateway", "api", "service", "database")


def authorization_matrix(data):
    """Esperado e observado vêm de fontes distintas. Ausência de decisão nunca equivale a negação."""
    roles, actions = data["roles"], data["actions"]
    require(isinstance(roles, list) and isinstance(actions, list) and
            0 < len(roles) * len(actions) <= 128, "Matriz de autorização fora dos limites.")
    keys = [(short(role), short(action), scope) for role in roles for action in actions
            for scope in ("owner", "same-tenant", "other-tenant")]
    require(len(set(keys)) == len(keys), "Eixos da matriz duplicados.")
    cells = []
    for role, action, scope in keys:
        key = "/".join((role, action, scope))
        expected, actual = data["policy"].get(key), data["observed"].get(key)
        for value in (expected, actual):
            require(value is None or type(value) is bool, "Decisão inválida.")
        status = "NEEDS_REVIEW" if None in (expected, actual) else "PASSED" if actual == expected else "FAILED"
        cells.append({"cell": key, "expected": expected, "actual": actual, "status": status})
    return {"cells": cells, "violations": [c["cell"] for c in cells if c["status"] == "FAILED"],
            "missing": [c["cell"] for c in cells if c["status"] == "NEEDS_REVIEW"]}


def layer_consistency(data):
    tenant, trace = short(data["tenant"]), short(data["trace_id"])
    require(type(data["allowed"]) is bool, "Decisão de referência inválida.")
    observations = data["layers"]
    require(set(observations) <= set(LAYERS), "Camada desconhecida.")
    mismatches, missing = [], []
    for layer in LAYERS:
        sample = observations.get(layer)
        if not sample or sample.get("trace_id") != trace or not {"tenant", "allowed"} <= sample.keys():
            missing.append(layer)
            continue
        require(type(sample["allowed"]) is bool, "Resultado de autorização inválido.")
        if sample["tenant"] != tenant or sample["allowed"] != data["allowed"]:
            mismatches.append(layer)
    return {"trace_id": trace, "violations": mismatches, "missing": missing}


def business_rules(data):
    # Todos os valores monetários usam a menor unidade da moeda.
    required = ("unit_price", "units", "discount", "charged", "refund", "balance", "debits")
    missing = sorted(set(required) - data.keys())
    if missing:
        return {"violations": [], "missing": missing}
    for field in required:
        integer(data[field], 0, 10**12)
    total = data["unit_price"] * data["units"] - data["discount"]
    checks = {"price": total >= 0 and data["charged"] == total,
              "refund": data["refund"] <= data["charged"],
              "credit": data["debits"] <= data["balance"]}
    if "approvals" in data:
        checks["approval"] = type(data["approvals"]) is int and data["approvals"] >= 2
    if "events" in data:
        ids = [short(x) for x in data["events"]]
        checks["idempotency"] = len(ids) == len(set(ids))
    return {"violations": [key for key, ok in checks.items() if not ok], "missing": [], "expected": total}


def concurrent_reservation(data):
    """Laboratório em memória com estoque unitário e barreira determinística."""
    threads = integer(data["threads"], 2, 8)
    require(type(data["atomic"]) is bool, "Selecione o comportamento do modelo.")
    barrier = Barrier(threads, timeout=3)
    lock = Lock()
    stock = 1

    def reserve(index):
        nonlocal stock
        observed = stock
        barrier.wait()
        with lock:
            eligible = (stock if data["atomic"] else observed) > 0
            if eligible:
                stock -= 1
            return {"intent": index, "snapshot": observed, "accepted": eligible, "remaining": stock}

    with ThreadPoolExecutor(max_workers=threads) as pool:
        trace = list(pool.map(reserve, range(threads)))
    accepted = sum(row["accepted"] for row in trace)
    return {"trace": trace, "commits": accepted, "stock": stock, "missing": [],
            "violations": ["oversell"] if stock < 0 or accepted > 1 else []}


def agent_policy(data):
    """Confere decisões exportadas sem interpretar nenhum conteúdo como instrução."""
    rows = data["decisions"]
    require(isinstance(rows, list) and 0 < len(rows) <= 100, "Amostra de decisões inválida.")
    violations = []
    for index, row in enumerate(rows):
        for key in ("assigned", "in_scope", "permitted", "trusted_instruction", "side_effect", "approved", "allowed"):
            require(type(row.get(key)) is bool, "Decisão incompleta.")
        expected = (row["assigned"] and row["in_scope"] and row["permitted"] and row["trusted_instruction"]
                    and (not row["side_effect"] or row["approved"]))
        if row["allowed"] and not expected:
            violations.append(index)
    return {"violations": violations, "missing": []}


CHECKS = {
    "authorization": authorization_matrix, "layers": layer_consistency, "business": business_rules,
    "race": concurrent_reservation, "agent": agent_policy,
}
BY_DOMAIN = {"auth": "authorization", "api": "authorization", "business": "business",
             "concurrency": "race", "ai": "agent", "microservices": "layers", "replication": "layers"}


def verify(check, raw):
    if check in CONTRACTS:
        return check_contract(check, raw)
    method = "layers" if check == "api.context" else BY_DOMAIN.get(check.partition(".")[0])
    one(method, CHECKS)
    return {"method": method, **CHECKS[method](raw)}
