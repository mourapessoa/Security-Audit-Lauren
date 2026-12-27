"""Entrada única de evidências e conclusões. Nunca importar conteúdo bruto de ferramentas."""
import re
from datetime import datetime, timezone

from memory import digest, integer, note, one, require, short
from analysis import review
from distributed import RELATIONS
from organization import CATEGORIES, TYPES, control_assessment
from checklist import OUTCOMES, SEVERITIES
from planner import scopes

KINDS = "scanner code config http-request http-response log metadata network cve control-test policy audit-record database screenshot trace".split()
VALIDATIONS = "confirmed fixed partial still-vulnerable unvalidated false-positive".split()


def stamp(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    require(dt.tzinfo is not None, "Timestamp precisa de fuso horário.")
    return dt.astimezone(timezone.utc).isoformat()


def record(j, audit, task, raw):
    kind = one(raw["kind"], KINDS)
    data = {"kind": kind, "description": note(raw["description"]), "result": note(raw["result"]),
            "artifact": note(raw["artifact"]), "tool": short(raw["tool"]),
            "confidence": one(raw["confidence"], ("low", "medium", "high")),
            "validation": one(raw["validation"], ("observed", "hypothesis", "verified"))}
    if "simulation" in raw:
        simulations = j.rows(audit, kind="Simulation", task=task["id"])
        sim = next((e for e in simulations if e["id"] == raw["simulation"]), None)
        require(sim and kind == "control-test", "Simulação fora da tarefa.")
        data.update(simulation=sim["id"], source="synthetic")
        for field in ("trace_id", "transaction_id", "proof_sha256"):
            if field in sim["data"]:
                data[field] = sim["data"][field]
    if "execution_reference" in raw:
        executions = {e["id"]: e["data"] for e in j.rows(audit, kind="ToolExecution", task=task["id"])}
        ref = one(raw["execution_reference"], executions)
        data["execution_reference"] = ref
        execution = executions[ref]
        require(execution["status"] != "generated", "Gerar o teste não comprova sua execução.")
        if data["validation"] == "verified":
            require(execution["status"] not in ("unavailable", "timeout", "error"),
                    "Erro operacional não comprova conclusão técnica.")
        if execution["adapter"] == "verify":
            data["source"] = "synthetic"
            data["incomplete"] = bool(execution.get("missing"))
            data["divergence"] = bool(execution.get("violations"))
    if "artifact_sha256" in raw:
        require(re.fullmatch(r"[0-9a-f]{64}", raw["artifact_sha256"]), "SHA-256 do artefato inválido.")
        data["artifact_sha256"] = raw["artifact_sha256"]
    if kind in ("http-request", "http-response"):
        http = raw["http"]
        # Aceitar apenas campos enumerados. URL, query, headers, corpos e cookies nunca são serializados.
        safe = {"method": one(http["method"], ("GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS")),
                "observed_at": stamp(http["observed_at"]), "pair": integer(http["pair"], 1, 999999)}
        if kind == "http-response":
            safe["status"] = integer(http["status"], 100, 599)
        data["http"] = safe
    data["record_sha256"] = digest(data)
    eid = j.add(audit, "Evidence", data, asset=task["asset"], task=task["id"], worker=task["worker"])
    return eid, data


def score(raw):
    if not raw:
        return {}
    vector = raw["vector"]
    require(isinstance(vector, str) and len(vector) <= 300 and re.fullmatch(r"CVSS:4\.0(?:/[A-Z]+:[A-Z]+)+", vector),
            "Use vetor CVSS 4.0 revisado na calculadora FIRST.")
    parts = [s.split(":") for s in vector.split("/")[1:]]
    metrics = dict(parts)
    base = {"AV": "NALP", "AC": "LH", "AT": "NP", "PR": "NLH", "UI": "NPA", "VC": "HLN",
            "VI": "HLN", "VA": "HLN", "SC": "HLN", "SI": "HLN", "SA": "HLN"}
    require(len(parts) == len(metrics) and all(metrics.get(k) in list(v) for k, v in base.items()),
            "Métricas base CVSS ausentes ou inválidas.")
    require(type(raw["score"]) in (float, int) and 0 <= raw["score"] <= 10 and round(raw["score"], 1) == raw["score"],
            "Pontuação CVSS inválida.")
    return {"vector": vector, "score": raw["score"], "source": note(raw["source"])}


def support(indexes, entries, verified=False):
    require(isinstance(indexes, list) and indexes, "Vincule evidência específica à conclusão.")
    selected = [entries[integer(i, 0, len(entries) - 1)] for i in indexes]
    if verified:
        require(any(e["validation"] == "verified" and e["confidence"] != "low" for _, e in selected),
                "É necessária evidência técnica verificada com confiança suficiente.")
    return [i for i, _ in selected]


def submit(j, audit, rows, task, raw):
    tid, asset, worker = task["id"], task["asset"], task["worker"]
    anchor = dict(asset=asset, task=tid, worker=worker)
    raw_evidence = raw.get("evidence", [])
    findings = raw.get("findings", [])
    require(isinstance(raw_evidence, list) and len(raw_evidence) <= 32 and isinstance(findings, list)
            and len(findings) <= 32, "Limite de evidências ou achados excedido.")
    entries = [record(j, audit, task, e) for e in raw_evidence]
    outcome = one(raw["outcome"], OUTCOMES)
    facets = review(raw, task["data"]["depth"], outcome)
    summary = note(raw["summary"])
    limitation = note(raw["limitation"])
    confidence = one(raw["confidence"], ("low", "medium", "high"))
    recommendation = note(raw["recommendation"])
    require(outcome != "approved" or any(e["validation"] == "verified" for _, e in entries),
            "Controle aprovado exige evidência verificada.")
    if outcome == "approved":
        require(not any(e.get("incomplete") or e.get("divergence") for _, e in entries),
                "A prova vinculada contém lacunas ou divergências. Revise a conclusão.")
    check = task["data"]["check"]
    category = check.partition(".")[0]
    parent_finding = task["data"]["finding"]
    control = {} if parent_finding else control_assessment(raw, entries, category)
    test_id = task["data"]["test_id"]
    created = []
    if parent_finding:
        require(not findings and "validation" in raw, "Reteste deve atualizar o achado original.")
        v = raw["validation"]
        status = one(v["status"], VALIDATIONS)
        refs = support(v["evidence"], entries, status != "unvalidated") if status != "unvalidated" or v.get("evidence") else []
        expected = {"confirmed": "issue", "partial": "issue", "still-vulnerable": "issue",
                    "fixed": "approved", "false-positive": "approved", "unvalidated": "needs-validation"}
        require(outcome == expected[status], "Resultado e revalidação incompatíveis.")
        analysis = task["data"]["purpose"] == "analysis"
        if analysis:
            require(status in ("confirmed", "unvalidated", "false-positive"), "A primeira análise não encerra uma correção.")
        validation = {"status": status, "comparison": note(v["comparison"]), "evidence": refs,
                      "recommendation": recommendation, "test_id": test_id}
        if analysis:
            validation.update(root_cause=note(v["root_cause"]), impact=note(v["impact"]),
                              severity=one(v["severity"], SEVERITIES))
        j.add(audit, "Validation", validation, parent=parent_finding, **anchor)
        next_state = {"fixed": "VERIFIED", "false-positive": "FALSE_POSITIVE",
                      "unvalidated": "VALIDATION_REQUIRED"}.get(status, "REMEDIATION_PROPOSED")
        j.add(audit, "Treatment", {"status": next_state, "reason": validation["comparison"]},
              parent=parent_finding, **anchor)
    else:
        require("validation" not in raw, "Validação exige tarefa específica.")
        statuses = []
        known = {e["data"]["fingerprint"]: e["id"] for e in rows if e["kind"] == "Finding"}
        for f in findings:
            status = one(f["status"], ("confirmed", "suspected", "hypothesis", "false-positive", "unvalidated"))
            statuses.append(status)
            refs = support(f["evidence"], entries, status in ("confirmed", "false-positive"))
            if status == "confirmed":
                require(any(e["validation"] == "verified" and e["confidence"] != "low"
                            and e.get("divergence", True) for ref, e in entries if ref in refs),
                        "Amostra sem divergência não comprova achado.")
            title, location = note(f["title"]), note(f["location"])
            default_type = "ORGANIZATIONAL_CONTROL_GAP" if category in CATEGORIES else "TECHNICAL_VULNERABILITY"
            classification = one(f.get("classification", default_type), TYPES)
            require(category not in CATEGORIES or classification != "TECHNICAL_VULNERABILITY",
                    "Use a classificação organizacional pertinente.")
            fingerprint = digest([asset, title.casefold(), location, classification])
            data = {"title": title, "classification": classification, "location": location, "status": status, "description": note(f.get("description", summary)),
                    "impact": note(f["impact"]), "fix": note(f["fix"]), "severity": one(f["severity"], SEVERITIES),
                    "cvss": score(f.get("cvss")), "evidence": refs, "check": check, "category": check.partition(".")[0],
                    "test_id": test_id, "confidence": confidence, "fingerprint": fingerprint}
            if fingerprint in known:
                fid = known[fingerprint]
                require(fid not in created, "Achado duplicado na mesma resposta.")
                j.add(audit, "FindingLink", data, parent=fid, **anchor)
            else:
                fid = j.add(audit, "Finding", data, **anchor)
                known[fingerprint] = fid
            created.append(fid)
        require((outcome == "issue") == ("confirmed" in statuses), "Achado confirmado exige resultado issue.")
        if statuses and "confirmed" not in statuses and any(s != "false-positive" for s in statuses):
            require(outcome == "needs-validation", "Hipóteses exigem validação.")
    for obs in raw.get("observations", []):
        require(entries, "Observação exige origem técnica.")
        related = obs.get("target")
        refs = support(obs["evidence"], entries)
        data = {"summary": note(obs["summary"]), "confidence": one(obs["confidence"], ("observed", "hypothesis")),
                "evidence": refs}
        if related:
            data["provenance"] = one(obs.get("provenance", "UNVERIFIED"), ("OBSERVED", "DOCUMENTED", "INFERRED", "UNVERIFIED"))
            if data["provenance"] == "OBSERVED":
                require(data["confidence"] == "observed", "Relação observada exige fonte observada.")
                support(obs["evidence"], entries, True)
            require(related != asset, "Indique outro ativo para esta relação.")
            require(related in scopes(rows), "Relacionamento fora do escopo.")
            data.update(target=related, relation=one(obs["relation"], (*RELATIONS, "uses", "hosts", "depends-on", "exposes", "part-of", "assigned-to", "governs", "integrates", "owns")))
        j.add(audit, "AssetRelationship" if related else "Observation", data, **anchor)
    result = j.add(audit, "Result", {**control, "outcome": outcome, "summary": summary, "limitation": limitation,
                                     "confidence": confidence, "recommendation": recommendation,
                                     "submission": digest(raw), "evidence": [i for i, _ in entries],
                                     "findings": created, "test_id": test_id, "review": facets,
                                     "severity": min((f["severity"] for f in findings), key=SEVERITIES.index, default=None)},
                   **anchor)
    return {"result": result, "findings": created, "evidence": [i for i, _ in entries]}
