"""Hipóteses sobre controles e correlação de impactos documentados, sem interpretador de comandos."""
from checklist import SEVERITIES
from state_machine import finding_status
from memory import digest, note, one, require

DEPTHS = ("STANDARD", "DEEP", "EXPERT")
FACETS = {
    "STANDARD": ("condition",),
    "DEEP": ("condition", "variations", "boundaries"),
    "EXPERT": ("condition", "variations", "boundaries", "dependencies", "combined_impact"),
}


def review(raw, depth, outcome):
    if outcome in ("blocked", "not-applicable", "needs-validation"):
        return {}
    return {field: note(raw["review"][field]) for field in FACETS[depth]}


def hypotheses(rows):
    items = {}
    for event in rows:
        if event["kind"] == "Hypothesis":
            items[event["id"]] = dict(event["data"], hypothesis_id=event["id"])
        elif event["kind"] == "Investigation":
            items[event["parent"]].update(event["data"])
    return items


def related_assets(rows, key):
    related = {key}
    for e in rows:
        if e["kind"] == "AssetRelationship":
            pair = {e["asset"], e["data"]["target"]}
            if key in pair:
                related.update(pair)
    return related


def proposal(raw, item, rows, evidence_ids, findings):
    description = note(raw["description"])
    affected = raw.get("affected_assets", [item["asset"]])
    require(isinstance(affected, list) and item["asset"] in affected and
            set(affected) <= related_assets(rows, item["asset"]), "Hipótese fora do contexto autorizado.")
    require(evidence_ids, "Uma hipótese exige referência à observação de origem.")
    key = digest([item["asset"], item["check"], " ".join(description.casefold().split())])
    return {"origin_test_id": item["test_id"], "category": item["category"], "description": description,
            "title": note(raw.get("title", description)), "reasoning": note(raw["reasoning"]),
            "potential_impact": note(raw.get("potential_impact", "A avaliar na amostra.")),
            "required_permissions": "Leitura dos artefatos autorizados", "related_components": sorted(set(affected)),
            "confidence": one(raw.get("confidence", "low"), ("low", "medium", "high")), "affected_assets": sorted(set(affected)),
            "risk_level": one(raw["risk_level"], SEVERITIES),
            "likelihood": one(raw["likelihood"], ("low", "medium", "high")),
            "validation_method": note(raw["validation_method"]), "status": "GENERATED",
            "evidence_ids": evidence_ids, "related_findings": findings, "fingerprint": key,
            "next_action": "Avaliar evidência complementar no escopo inicial."}


SCENARIOS = ("authorization", "backoffice", "accounts", "integrations", "privacy", "detection", "distributed")
SCENARIO_STATES = ("THEORETICAL", "EVIDENCED", "REPRODUCED", "CONFIRMED", "UNVALIDATED", "DISCARDED")


def scenarios(rows):
    current = {e["data"]["scenario_id"]: e["data"] for e in rows if e["kind"] == "Scenario"}
    states = finding_status(rows)
    for sid, data in current.items():
        if data["validation_status"] != "DISCARDED" and any(
                states[fid] in ("false-positive", "fixed") for fid in data["related_findings"]):
            current[sid] = dict(data, validation_status="UNVALIDATED", review_required=True,
                                prior_status=data["validation_status"])
    return current


def correlate(j, audit, rows, raw):
    """Reúne condições documentadas. O caminho descreve vínculos de controle, sem ações executáveis."""
    members = raw["findings"]
    require(isinstance(members, list) and len(set(members)) >= 2, "Vincule pelo menos dois achados distintos.")
    members = sorted(set(members))
    found = {e["id"]: e for e in rows if e["kind"] == "Finding"}
    require(set(members) <= found.keys(), "Achado fora da auditoria.")
    assets = sorted({found[k]["asset"] for k in members})
    status = one(raw["validation_status"], SCENARIO_STATES)
    category = one(raw["category"], SCENARIOS)
    evidence = {e["id"]: e for e in rows if e["kind"] == "Evidence"}
    path, refs = [], set()
    for fid in members:
        item = found[fid]
        links = [e for e in rows if e["parent"] == fid and e["kind"] in ("Validation", "FindingLink")]
        supporting = set(item["data"]["evidence"])
        for link in links:
            supporting.update(link["data"]["evidence"])
        refs.update(supporting)
        path.append({"asset": item["asset"], "finding": fid, "test_id": item["data"]["test_id"],
                     "condition": item["data"]["title"], "impact": item["data"]["impact"], "evidence_ids": sorted(supporting)})
    relations = [e for e in rows if e["kind"] == "AssetRelationship" and
                 e["asset"] in assets and e["data"]["target"] in assets]
    connected = {assets[0]}
    for _ in assets:
        for edge in relations:
            pair = {edge["asset"], edge["data"]["target"]}
            if edge["data"].get("provenance") == "OBSERVED" and pair & connected:
                connected.update(pair)
    for edge in relations:
        refs.update(edge["data"]["evidence"])
    if status in ("EVIDENCED", "REPRODUCED", "CONFIRMED"):
        states = finding_status(rows)
        require(all(states[fid] in ("confirmed", "still-vulnerable", "partial") for fid in members),
                "Confirme as condições individuais antes de validar o cenário.")
        require(connected == set(assets), "Falta vínculo observado entre os ativos.")
        for part in path:
            require(any(evidence[k]["data"]["validation"] == "verified" for k in part["evidence_ids"]),
                    "Falta evidência verificada para uma condição.")
    impact = None
    if status in ("REPRODUCED", "CONFIRMED"):
        proof = one(raw["combined_evidence"], evidence)
        e = evidence[proof]
        require(e["asset"] in assets and e["data"]["kind"] == "control-test" and
                e["data"]["validation"] == "verified" and e["data"]["confidence"] == "high"
                and proof not in refs, "O impacto combinado exige prova específica e independente.")
        refs.add(proof)
        impact = note(raw["observed_impact"])
    related = [hid for hid, h in hypotheses(rows).items() if set(h["related_findings"]) & set(members)]
    sid = digest([audit, category, members])
    data = {"scenario_id": sid, "title": note(raw["title"]), "category": category,
            "description": note(raw["description"]), "entry_conditions": note(raw["entry_conditions"]),
            "affected_assets": assets, "related_findings": members, "related_hypotheses": related,
            "attack_path": path, "relations": [e["id"] for e in relations],
            "probability": one(raw.get("probability", "unknown"), ("unknown", "low", "medium", "high")),
            "required_permissions": note(raw["required_permissions"]), "potential_impact": note(raw["potential_impact"]),
            "observed_impact": impact, "evidence_ids": sorted(refs), "validation_status": status,
            "confidence": one(raw["confidence"], ("low", "medium", "high")),
            "risk_level": one(raw["risk_level"], SEVERITIES), "recommendations": note(raw["recommendations"])}
    previous = next((e for e in reversed(rows) if e["kind"] == "Scenario" and e["data"]["scenario_id"] == sid), None)
    if not previous or previous["data"] != data:
        j.add(audit, "Scenario", data, parent=previous["id"] if previous else "", asset=assets[0])
    return data

# Regras de correlação defensiva. Só sugerem revisão, nunca confirmam o impacto.
RULES = {
    "authorization": ({"api.object", "auth.access", "api.tenant"}, {"api.fields", "privacy.exposure", "data.tenant"}),
    "backoffice": ({"auth.admin", "api.internal", "pam.admin"}, {"logging.queries", "logging.changes", "insider.shared"}),
    "accounts": ({"insider.shared", "pam.admin", "iam.review"}, {"auth.mfa", "iam.mfa", "logging.queries"}),
    "integrations": ({"vendor.access", "vendor.review", "iam.external"}, {"api.object", "api.internal", "api.tenant", "api.integration"}),
    "privacy": ({"privacy.exposure", "data.tenant", "api.fields"}, {"privacy.export", "logging.queries", "api.object"}),
    "detection": ({"logging.queries", "logging.changes", "logging.alerts"}, {"api.object", "vendor.access", "iam.mfa"}),
    "distributed": ({"replication.cache", "transaction.idempotency", "concurrency.race", "federation.revocation"},
                    {"replication.lag", "events.duplicate", "resilience.retry", "replication.cache"}),
}


def suggest_scenarios(j, audit, rows):
    """Projeta pares ou grupos de condições relacionadas sobre os ativos já observados."""
    states = finding_status(rows)
    found = [e for e in rows if e["kind"] in ("Finding", "FindingLink") and e["data"]["status"] == "confirmed"
             and states[e["id"] if e["kind"] == "Finding" else e["parent"]] == "confirmed"]
    existing = scenarios(rows)
    for key in {e["asset"] for e in found}:
        linked = related_assets(rows, key)
        neighborhood = [e for e in found if e["asset"] in linked]
        for category, (left, right) in RULES.items():
            relevant = [e for e in neighborhood if e["data"]["check"] in left | right]
            if not any(e["asset"] == key and e["data"]["check"] in left for e in relevant):
                continue
            if not any(e["data"]["check"] in right for e in relevant):
                continue
            ids = sorted({e["id"] if e["kind"] == "Finding" else e["parent"] for e in relevant})
            if len(ids) < 2 or digest([audit, category, ids]) in existing:
                continue
            names = list(dict.fromkeys(e["data"]["title"] for e in relevant))
            raw = {"findings": ids, "category": category, "validation_status": "THEORETICAL",
                   "title": "Revisar controles relacionados de " + category,
                   "description": " e ".join(names)[:1100], "entry_conditions": "Confirmar período, versão e fronteira comuns.",
                   "required_permissions": "Verificar matriz de permissões aplicável.",
                   "potential_impact": "Possível perda conjunta de garantias. Avaliar efeito no negócio.",
                   "confidence": "low", "risk_level": min((e["data"]["severity"] for e in relevant), key=SEVERITIES.index),
                   "recommendations": "Validar os vínculos e revisar a eficácia conjunta dos controles."}
            data = correlate(j, audit, rows, raw)
            existing[data["scenario_id"]] = data
