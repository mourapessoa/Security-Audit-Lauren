"""Porta de entrada e saída para Codex, revisão humana ou outro provedor local."""
from memory import RUNTIME, require
from checklist import checklist
from workers import instructions
from language_review import route


def packet(task, rows):
    ids = set(task["data"]["context"])
    return {"language_profiles": route(task["data"]["files"]), "audit": task["audit"], "instructions": instructions(task["worker"]),
            "contract": RUNTIME["contract"], "task": task["id"], "worker": task["worker"],
            "asset": task["asset"], "assignment": task["data"],
            "test": checklist(rows)[task["data"]["test_id"]],
            "context": [e for e in rows if e["id"] in ids]}


def response(value):
    require(isinstance(value, dict) and value.get("contract") == RUNTIME["contract"],
            "Contrato de retorno desconhecido.")
    require(set(value) == {"contract", "task", "worker", "result"}, "Campos inesperados no retorno.")
    require(isinstance(value.get("result"), dict), "Resultado estruturado ausente.")
    return value["result"]
