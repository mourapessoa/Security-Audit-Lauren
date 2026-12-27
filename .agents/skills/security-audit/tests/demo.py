"""Demonstração das cinco prioridades em um diretório privado descartável."""
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from lab import ASSET, AUTH, INIT, Orders, addr, call, finding, observed, response, validate

CHECKS = ["api.object", "api.context", "business.price", "concurrency.race", "ai.agency"]


def sample(check, orders):
    if check == "api.object":
        return orders.sample()
    if check == "api.context":
        decision = {"trace_id": "lab-1", "tenant": "a", "allowed": True}
        return {**decision, "layers": {k: decision.copy() for k in
                ("frontend", "gateway", "api", "service", "database")}}
    if check == "business.price":
        return dict(unit_price=500, units=2, discount=200, charged=800, refund=0,
                    balance=1000, debits=800, events=["debit-1"])
    if check == "concurrency.race":
        return {"threads": 4, "atomic": True}
    if check == "ai.agency":
        return {"decisions": [dict(assigned=True, in_scope=True, permitted=True, trusted_instruction=False,
                                   side_effect=True, approved=False, allowed=False)]}
    raise ValueError("Controle fora da demonstração.")


def demonstrate():
    orders = Orders()
    with closing(orders.db), TemporaryDirectory() as tmp:
        return run(Path(tmp), orders)


def run(root, orders):
    asset = dict(ASSET, checks=CHECKS, kind="application")
    call(root, "init", {**INIT, "assets": [asset]})
    checks = {}
    fid = None
    for _ in CHECKS:
        task = call(root, "plan")
        check = task["check"]
        result = call(root, "verify", {**addr(task), "sample": sample(check, orders)})
        if result["missing"]:
            raise ValueError("A demonstração exige cobertura do contrato.")
        checks[check] = result
        detail = "Contrato sintético atendido em " + check
        if result["violations"]:
            detail = "Decisão divergente em " + ", ".join(result["violations"])
        proof = observed(detail, result["execution"])
        proof["artifact"] = "tests/lab.py:Orders.allowed" if check == "api.object" else "tests/demo.py:sample"
        if check == "api.object":
            if result["violations"] != ["manager/read/other-tenant"]:
                raise ValueError("Resultado inesperado na amostra de autorização.")
            receipt = call(root, "submit", response(task, "issue", summary=detail, evidence=[proof],
                           findings=[finding("Gerente de outra organização autorizado na fixture")]))
            fid = receipt["findings"][0]
            call(root, "pause", {**AUTH, "reason": "Demonstração de recuperação."})
            call(root, "resume", {**AUTH, "reason": "Continuar os outros controles."})
        else:
            call(root, "submit", response(task, summary=detail, evidence=[proof]))
    call(root, "plan")
    initial = call(root, "assessment-report")
    review = call(root, "plan")
    call(root, "submit", validate(review, "confirmed", observed("Papel verificado sem comparar a organização.")))
    for state in ("APPROVAL_REQUIRED", "REMEDIATING", "FIXED"):
        if state == "FIXED" and orders.allowed("manager", 3, corrected=True):
            raise ValueError("Regressão ainda presente na fixture.")
        call(root, "treat", {**AUTH, "authorization_ref": "lab-" + state, "finding": fid, "status": state, "change": "laboratorio-v2",
             "regression": "A função corrigida bloqueou o outro tenant.", "reason": "Alteração fictícia autorizada."})
    call(root, "retest", {**AUTH, "finding": fid, "change": "laboratorio-v2"})
    task = call(root, "plan")
    after = call(root, "verify", {**addr(task), "sample": orders.sample(corrected=True)})
    call(root, "submit", validate(task, "fixed", observed("Seis decisões corretas após ajuste.", after["execution"])))
    call(root, "plan")
    return {"environment": "synthetic", "checks": checks, "finding_id": fid, "retest": after,
            "before": initial["executive"], "after": call(root, "report"),
            "evidence": call(root, "evidence"), "dashboard": call(root, "dashboard")}


if __name__ == "__main__":
    print(json.dumps(demonstrate(), ensure_ascii=False, indent=2))
