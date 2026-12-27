"""Aplicação fictícia e cliente do Engine. Sem rede, usuários reais ou recursos do projeto."""
import sqlite3
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

from engine import execute
from memory import Journal

AUTH = {"authorized": True, "authorization_ref": "laboratorio"}
ASSET = {"key": "orders", "kind": "api", "source": "contrato sintético", "confidence": "observed"}
INIT = {**AUTH, "goal": "Verificar entrega sintética", "architecture": "Pedidos em SQLite"}


class Orders:
    """Laboratório estritamente em memória. A revisão inicial omite a regra de organização."""

    def __init__(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("CREATE TABLE orders(id INTEGER PRIMARY KEY, owner TEXT, tenant TEXT)")
        self.db.executemany("INSERT INTO orders VALUES(?,?,?)", [(1, "me", "a"), (2, "other", "a"), (3, "other", "b")])

    def allowed(self, role, row_id, corrected):
        owner, tenant = self.db.execute("SELECT owner, tenant FROM orders WHERE id=?", (row_id,)).fetchone()
        if corrected and tenant != "a":
            return False
        return owner == "me" or role == "manager"

    def sample(self, corrected=False):
        policy, observed = {}, {}
        roles = ["member", "manager"]
        for role in roles:
            for i, scope in enumerate(("owner", "same-tenant", "other-tenant"), 1):
                cell = f"{role}/read/{scope}"
                policy[cell] = scope == "owner" or (scope == "same-tenant" and role == "manager")
                observed[cell] = self.allowed(role, i, corrected)
        return {"roles": roles, "actions": ["read"], "policy": policy, "observed": observed}


def call(root, op, data=None, audit="sec-1"):
    # Fechar e reabrir em cada passo garante que o progresso não depende de objetos Python vivos.
    project = root / "project"
    project.mkdir(exist_ok=True)
    j = Journal(root / "state", project, create=op == "init")
    try:
        with j.db:
            j.db.execute("BEGIN IMMEDIATE")
            return execute(j, audit, op, data or {})
    finally:
        j.db.close()


def addr(task):
    return {"task": task["task"], "worker": task["worker"]}


def observed(text, execution=None):
    item = {"kind": "control-test", "artifact": "tests/lab.py", "tool": "fixture",
            "description": "Observação no modelo sintético", "result": text,
            "confidence": "high", "validation": "verified"}
    if execution:
        item["execution_reference"] = execution
    return item


def finding(title, **fields):
    return {"title": title, "location": "tests/lab.py:Orders.allowed", "severity": "HIGH",
            "status": "confirmed", "impact": "Decisão indevida no exemplo.",
            "fix": "Conferir a regra antes de autorizar.", "evidence": [0], **fields}


def response(task, outcome="approved", **fields):
    result = {"outcome": outcome, "confidence": "high", "summary": "Resultado da fixture local.",
              "review": {"condition": "Decisão por contrato", "variations": "Papéis distintos",
                         "boundaries": "Limite do tenant", "dependencies": "SQLite isolado",
                         "combined_impact": "Apenas o comportamento demonstrado"},
              "limitation": "Amostra sintética.", "recommendation": "Manter o teste de regressão.",
              "evidence": [observed("Controle da fixture revisado.")], **fields}
    return {"contract": "security-audit/v1", **addr(task), "result": result}


def validate(task, verdict, proof):
    valid = verdict in ("fixed", "false-positive")
    outcome = "needs-validation" if verdict == "unvalidated" else "approved" if valid else "issue"
    return response(task, outcome, evidence=[proof], validation={
        "status": verdict, "evidence": [0], "comparison": proof["result"],
        "root_cause": "Regra de organização ausente.", "impact": "Isolamento incompleto na fixture.", "severity": "HIGH"})
