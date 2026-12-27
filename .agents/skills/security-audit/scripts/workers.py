"""Especialistas instruídos pelos perfis Markdown. Recebem apenas uma atribuição."""
from pathlib import Path

from memory import RUNTIME, require
from controls import BY_DOMAIN, CONTRACTS
from distributed import CATEGORIES as DISTRIBUTED

DOMAINS = RUNTIME["workers"]
ADAPTERS = {"dependencies": "dependency-audit", "code": "static-analysis", "secrets": "secrets-audit"}


def instructions(worker):
    require(worker in {*DOMAINS.values(), "authorization", "validation", "remediation"}, "Especialista desconhecido.")
    directory = Path(__file__).resolve().parents[1] / "agents" / "workers"
    return (directory / (worker + ".md")).read_text(encoding="utf-8")


def allowed_tools(check, spec, trigger):
    domain = check.partition(".")[0]
    tools = ["manual"]
    if check in CONTRACTS or domain in BY_DOMAIN:
        tools.append("verify")
    if check in CONTRACTS:
        tools.append("regression")
    if domain in DISTRIBUTED:
        tools.append("simulate")
    if domain in ADAPTERS and not trigger and spec["files"]:
        tools.append(ADAPTERS[domain])
    return tools

def specialist(check):
    return RUNTIME["overrides"].get(check, DOMAINS[check.partition(".")[0]])
