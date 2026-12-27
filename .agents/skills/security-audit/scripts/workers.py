"""Especialistas instruídos pelos perfis Markdown. Recebem apenas uma atribuição."""
from pathlib import Path

from memory import require
from controls import BY_DOMAIN, CONTRACTS
from organization import CATEGORIES
from distributed import CATEGORIES as DISTRIBUTED

DOMAINS = {
    **dict.fromkeys(DISTRIBUTED, "distributed"),
    **dict.fromkeys(CATEGORIES, "organizational"),
    "osint": "osint", "network": "network", "infra": "infrastructure", "web": "web",
    "frontend": "web", "api": "api", "auth": "authentication", "business": "business-logic", "injection": "injection",
    "dependencies": "vulnerability", "cloud": "cloud", "mobile": "mobile",
    "iot": "iot", "ai": "ai-security", "code": "code-analysis",
    "data": "database", "secrets": "code-analysis", "privacy": "code-analysis",
}
DOMAINS["microservices"] = "microservices"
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
    if check in ("api.object", "api.tenant", "api.function", "auth.access", "auth.admin"):
        return "authorization"
    return DOMAINS[check.partition(".")[0]]
