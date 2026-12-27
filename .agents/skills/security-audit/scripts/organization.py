"""Organizational Security Intelligence. Evidência documental, operacional e de eficácia."""
from memory import note, one, require

CATEGORIES = {
    "iam": "Identity & Access Management", "pam": "Privileged Access Management",
    "insider": "Insider Threat & Internal Risk", "governance": "Data Security & Data Governance",
    "infrastructure": "Infrastructure Governance", "logging": "Logging & Monitoring",
    "incident": "Incident Response", "vendor": "Third-Party & Vendor Risk",
    "changes": "Change Management", "recovery": "Backup & Disaster Recovery",
    "compliance": "Security Policies & Compliance", "supply": "Supply Chain Security",
    "credentials": "Secrets & Credential Governance", "inventory": "Asset Inventory & Ownership",
    "continuity": "Business Continuity",
}
TYPES = ("TECHNICAL_VULNERABILITY", "ORGANIZATIONAL_CONTROL_GAP", "GOVERNANCE_GAP",
         "OPERATIONAL_RISK", "COMPLIANCE_GAP", "THIRD_PARTY_RISK", "INFORMATIONAL")
LEVELS = ("DOCUMENTED", "IMPLEMENTED", "OPERATIONAL", "TESTED", "INEFFECTIVE", "ABSENT", "INSUFFICIENT_EVIDENCE")
ORG_KINDS = {
    "organization": tuple(CATEGORIES), "group": ("iam",), "database": ("data",), "person-alias": ("iam",), "identity": ("iam", "insider"), "account": ("iam", "pam"),
    "permission": ("pam",), "repository": ("supply",), "dataset": ("governance",),
    "vendor": ("vendor",), "integration": ("vendor",), "control": ("compliance",), "policy": ("compliance",),
}


def control_assessment(raw, entries, category):
    if category not in CATEGORIES or raw["outcome"] == "not-applicable":
        return {}
    state = one(raw["control_state"], LEVELS)
    result = {"control_state": state, "sample": note(raw["sample"])}
    verified = {e["kind"] for _, e in entries if e["validation"] == "verified" and e["confidence"] != "low"}
    if state == "INSUFFICIENT_EVIDENCE":
        require(raw["outcome"] in ("blocked", "needs-validation"), "Ausência de prova é uma limitação.")
    if state in ("DOCUMENTED", "IMPLEMENTED"):
        require(raw["outcome"] == "needs-validation", "Ainda falta evidência de funcionamento.")
    if state in ("IMPLEMENTED", "OPERATIONAL", "TESTED", "ABSENT", "INEFFECTIVE"):
        require(verified - {"policy"}, "Forneça evidência verificada além da política.")
    if state in ("ABSENT", "INEFFECTIVE"):
        require(raw["outcome"] == "issue", "Uma deficiência comprovada exige achado.")
    if state == "OPERATIONAL":
        require(verified & {"log", "control-test", "audit-record"}, "Falta evidência de operação.")
    if state == "TESTED":
        require("control-test" in verified, "Falta resultado de teste de controle.")
    if raw["outcome"] == "issue":
        require(state in ("ABSENT", "INEFFECTIVE"), "Identifique o controle ausente ou ineficaz.")
    return result
