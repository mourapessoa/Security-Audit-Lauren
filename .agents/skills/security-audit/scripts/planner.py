"""Seleção de tarefas estáticas e projeções do journal. Apenas plan() emite Task."""
import ipaddress
import uuid
import re

from memory import RUNTIME, integer, note, one, relative, require, short

from analysis import DEPTHS, FACETS, hypotheses, proposal
from checklist import SEVERITIES, checklist, expand, specification
from state_machine import move, assigned, phase, results, stage, treatment
from organization import ORG_KINDS
from distributed import KINDS as DISTRIBUTED_KINDS
from workers import specialist, allowed_tools
from language_review import MAX_REFINEMENTS, PASSES, completion

KINDS = "domain subdomain ip port service technology version application api endpoint infrastructure dependency cloud device".split() + list(ORG_KINDS) + list(DISTRIBUTED_KINDS)
COST = RUNTIME["cost"]  # Reserva de tokens por atribuição, também usada no limite superior de ciclos.


def scope_item(raw):
    key = short(raw["key"])
    kind = one(raw["kind"], KINDS)
    identity = note(raw.get("identity", key))
    if kind in ("domain", "subdomain"):
        identity = identity.lower().rstrip(".")
        require(re.fullmatch(r"[a-z0-9.-]+", identity), "Use um nome DNS canônico.")
    elif kind == "ip" and "identity" in raw:
        identity = str(ipaddress.ip_address(identity))
    elif kind == "endpoint":
        require("?" not in identity and "#" not in identity and "://" not in identity, "Use alias ou rota sem parâmetros reais.")
    checks = expand(kind, raw.get("checks"))
    require(type(raw.get("approval_required", False)) is bool, "Indique se há aprovação individual.")
    dependencies = raw.get("depends_on", [])
    require(isinstance(dependencies, list), "Dependências inválidas.")
    files = raw.get("files", [])
    require(isinstance(files, list) and len(files) <= 64, "Lista de arquivos inválida.")
    return {"key": key, "kind": kind, "depends_on": [short(k) for k in dependencies],
            "approval_required": raw.get("approval_required", False), "tenant": short(raw.get("tenant", "default")), "identity": identity, "files": sorted({relative(p) for p in files}),
            "checks": checks, "depth": one(raw.get("depth", "DEEP"), DEPTHS), "source": note(raw["source"]),
            "confidence": one(raw["confidence"], ("observed", "hypothesis")),
            "priority": integer(raw.get("priority", 3), 1, 5)}


def scopes(rows):
    return {e["asset"]: e["data"] for e in rows if e["kind"] == "Asset"}


def define_tests(j, audit, asset):
    for check in asset["checks"]:
        j.add(audit, "Test", specification(asset, check), asset=asset["key"])


def limits(data):
    return {
        "operations": integer(data.get("operations", 120), 1, 2000),
        "cycles": integer(data.get("cycles", 120), 1, 50000),
        "parallel": integer(data.get("parallel", 1), 1, 8),
        "per_agent": integer(data.get("per_agent", 1), 1, 8),
        "per_tenant": integer(data.get("per_tenant", 2), 1, 8),
        "per_worker": integer(data.get("per_worker", 60), 1, 50000),
        "token_budget": integer(data.get("token_budget", 144000), COST, 60000000),
    }


def review_steps(j, audit, rows, item, task, result, receipt):
    """Uma iteração persistida por retorno. O mesmo Planner intercala o trabalho principal."""
    followup = item.get("language_review")
    if not followup and "completion" not in result:
        return
    anchor = {"task": task["id"], "asset": task["asset"], "worker": task["worker"]}
    outcome = result["outcome"]
    if followup:
        require("completion" not in result and not result.get("hypotheses"),
                "A revisão não abre ciclos aninhados.")
        if followup["phase"] == "refinement":
            return
        rid = followup["review_id"]
        root = item["origin_test_id"]
        review = next(e["data"] for e in rows if e["id"] == rid)
        number = followup["round"]
    else:
        require(item["front"] == "technical" and not result.get("hypotheses"),
                "Use uma única estratégia para a etapa técnica.")
        entries = {e["id"]: e for e in rows if e["kind"] == "Evidence" and e["task"] == task["id"]}
        review = completion(result["completion"], item["scope"]["files"],
                            [entries[k] for k in receipt["evidence"]], outcome)
        root = item["test_id"]
        rid = j.add(audit, "Completion", review, parent=root, **anchor)
        number = 0
    gaps = [s for s in review["steps"] if "evidence_id" in s]
    if not gaps:
        return
    rounds = [t for t in checklist(rows).values()
              if t.get("language_review", {}).get("review_id") == rid]
    reason = None
    if outcome == "issue":
        reason = "Achado registrado. Encerrar investigação repetitiva e conferir o controle."
    elif outcome in ("blocked", "not-applicable") or not receipt["evidence"]:
        reason = "Sem base para outra passagem. Preservar a limitação."
    elif number >= review["limit"]:
        reason = "Limite de passagens atingido sem presumir confirmação."
    elif number >= 5 and all(t["status"] == "PASSED" for t in rounds):
        reason = "Cinco verificações concluídas sem divergência. Refinar a conclusão."

    def add_child(phase_name, step, title, index):
        asset = scopes(rows)[task["asset"]]
        spec = specification(asset, item["check"])
        spec.update(origin_test_id=root, title=title, description=step["observed"], objective=title,
                    expected_result=step["expected"], tool_requirements=["manual"],
                    test_method="Conferência de evidência autorizada", scope=dict(spec["scope"], files=[step["file"]]),
                    language_review={"review_id": rid, "phase": phase_name, "round": index,
                                     "limit": review["limit"], "language": step["language"],
                                     "topic": step["topic"], "file": step["file"], "source": step["evidence_id"],
                                     "previous": receipt["result"]})
        tid = j.add(audit, "Test", spec, asset=task["asset"], parent=rid)
        j.add(audit, "Decision", {"reason": title, "test_id": tid}, parent=rid, asset=task["asset"])

    if reason is None:
        step = gaps[number % len(gaps)]
        add_child("review", step, PASSES[number], number + 1)
        return
    # A lista complementar só nasce depois do ciclo. Cada ponto vem de uma etapa observada.
    known = {(e["asset"], r["file"], r["topic"]) for e in rows if e["kind"] == "Test"
             and (r := e["data"].get("language_review")) and r["phase"] == "refinement"}
    extra = [s for s in gaps if (task["asset"], s["file"], s["topic"]) not in known]
    created = 0
    if number and outcome not in ("blocked", "not-applicable") and receipt["evidence"]:
        while created < len(extra) and len(known) + created < MAX_REFINEMENTS:
            step = extra[created]
            created += 1
            add_child("refinement", step, step["refine"], created)
    j.add(audit, "ReviewEnd", {"reason": reason, "rounds": number, "refinements": created,
          "remaining": len(extra) - created if number else 0}, parent=rid, **anchor)


def adapt(j, audit, rows, task, result, receipt):
    """Somente o Planner transforma uma pergunta fundamentada em subteste estático."""
    assignment = task["data"]
    if assignment["purpose"] != "assessment":
        require(not result.get("hypotheses") and "completion" not in result, "Subtestes pertencem à fase de avaliação.")
        return
    tests = checklist(rows)
    item = tests[assignment["test_id"]]
    review_steps(j, audit, rows, item, task, result, receipt)
    known = hypotheses(rows)
    hid = item.get("hypothesis_id")
    if hid:
        current = known[hid]
        status = {"issue": "CONFIRMED", "approved": "REJECTED", "not-applicable": "DEFERRED"}.get(
            result["outcome"], "INCONCLUSIVE")
        j.add(audit, "Investigation", {"status": status, "next_action": note(result["recommendation"]),
              "evidence_ids": list(dict.fromkeys(current["evidence_ids"] + receipt["evidence"])),
              "related_findings": list(dict.fromkeys(current["related_findings"] + receipt["findings"]))},
              parent=hid, task=task["id"], asset=task["asset"], worker=task["worker"])
    fingerprints = {h["fingerprint"] for h in known.values()}
    for suggested in result.get("hypotheses", []):
        data = proposal(suggested, item, rows, receipt["evidence"], receipt["findings"])
        if data["fingerprint"] in fingerprints:
            continue
        fingerprints.add(data["fingerprint"])
        hid = j.add(audit, "Hypothesis", data, task=task["id"], parent=item["test_id"],
                    asset=task["asset"], worker=task["worker"])
        spec = specification(scopes(rows)[task["asset"]], item["check"])
        spec.update(origin_test_id=item["test_id"], hypothesis_id=hid, title=data["description"],
                    description=data["validation_method"], objective=data["description"],
                    tool_requirements=allowed_tools(item.get("base", item["check"]), {"files": []}, hid))
        tid = j.add(audit, "Test", spec, asset=task["asset"], parent=hid)
        j.add(audit, "Investigation", {"status": "PRIORITIZED", "test_id": tid},
              parent=hid, asset=task["asset"])
        j.add(audit, "Decision", {"reason": data["reasoning"], "test_id": tid}, parent=hid, asset=task["asset"])


def candidates(rows):
    tests = checklist(rows)
    if stage(rows) == "FINDING_REMEDIATION":
        states = treatment(rows)
        for finding in (e for e in rows if e["kind"] == "Finding"):
            fid = finding["id"]
            if states[fid] not in ("OPEN", "RETEST_REQUIRED"):
                continue
            purpose = "analysis" if states[fid] == "OPEN" else "retest"
            rank = 10 - SEVERITIES.index(finding["data"]["severity"])
            yield rank, tests[finding["data"]["test_id"]], fid, purpose
        return
    assets = scopes(rows)
    questions = hypotheses(rows)
    affected = {e["asset"] for e in rows if e["kind"] == "Finding" and
                e["data"]["status"] in ("confirmed", "suspected")}
    adjacent = set()
    for edge in (e for e in rows if e["kind"] == "AssetRelationship"):
        pair = {edge["asset"], edge["data"]["target"]}
        if pair & affected:
            adjacent.update(pair)
    for item in tests.values():
        if item["status"] != "PENDING":
            continue
        key = item["asset"]
        rank = assets[key]["priority"] + int(key in affected or key in adjacent)
        if item.get("hypothesis_id"):
            question = questions[item["hypothesis_id"]]
            rank = 10 - 2 * SEVERITIES.index(question["risk_level"])
            rank += ("low", "medium", "high").index(question["likelihood"])
        if "language_review" in item:
            rank = 0  # Alternar após os controles principais, respeitando dependências.
        yield rank, item, "", "assessment"


def context_for(rows, item, fid):
    context = {e["id"] for e in rows if e["kind"] == "Asset" and e["asset"] == item["asset"]}
    review = item.get("language_review")
    if review and not fid:
        return sorted({review["source"], review["previous"]})
    for e in rows:
        if e["kind"] == "AssetRelationship" and item["asset"] in (e["asset"], e["data"]["target"]):
            context.add(e["id"])
        if e["kind"] == "Observation" and e["asset"] == item["asset"]:
            context.add(e["id"])
        if fid and (e["id"] == fid or e["parent"] == fid):
            context.add(e["id"])
            context.update(e["data"].get("evidence", []))
        if item.get("hypothesis_id") == e["id"]:
            context.add(e["id"])
            context.update(e["data"]["evidence_ids"])
    return sorted(context)


def current_limits(rows):
    return next(e["data"]["limits"] for e in reversed(rows) if e["kind"] in ("Audit", "Budget"))


def plan(j, audit, rows):
    require(phase(rows) == "open", "Planejamento pausado ou encerrado.")
    tasks, done = assigned(rows), results(rows)
    active = [t for t in tasks if t["id"] not in done]
    assets = scopes(rows)
    budget = current_limits(rows)
    if len(active) >= budget["parallel"]:
        return {"task": None, "awaiting": active[0]["id"], "worker": active[0]["worker"], "reason": "Aguardar capacidade."}
    busy = {t["asset"] for t in active}
    unfinished = {t["asset"] for t in checklist(rows).values() if t["status"] in ("PENDING", "IN_PROGRESS")}
    options = sorted(candidates(rows), key=lambda o: -o[0])
    reason = "Aguardar decisão sobre os achados." if not options else "Limite de ciclos do Worker."
    if len(tasks) >= budget["cycles"] or (len(tasks) + 1) * COST > budget["token_budget"]:
        reason = "Orçamento esgotado."
    else:
        for rank, item, fid, purpose in options:
            key = item["asset"]
            base = item.get("base", item["check"])
            worker = specialist(base) if not fid else ("remediation" if purpose == "analysis" else "validation")
            spec = assets[key]
            if (key in busy or set(spec["depends_on"]) & unfinished or
                    sum(t["worker"] == worker for t in active) >= budget["per_agent"] or
                    sum(assets[t["asset"]]["tenant"] == spec["tenant"] for t in active) >= budget["per_tenant"]):
                reason = "Aguardar pré-requisito ou vaga para o ativo, tenant ou especialista."
                continue
            if sum(t["worker"] == worker for t in tasks) >= budget["per_worker"]:
                continue
            why = f"{purpose} · {item['title']} · prioridade {rank}"
            tools = allowed_tools(base, {"files": []}, fid) if fid else item["tool_requirements"]
            previous = [t for t in tasks if t["data"]["test_id"] == item["test_id"] and t["data"]["purpose"] == purpose]
            data = {"execution_id": uuid.uuid4().hex, "correlation_id": item["test_id"],
                    "retry_count": len(previous), "depends_on": spec["depends_on"],
                    "stop": "Risco de impacto, escopo insuficiente, orçamento esgotado ou ordem de pausa.",
                    "check": base, "item_id": item.get("item_id"), "test_id": item["test_id"], "purpose": purpose,
                    "finding": fid, "why": why, "scope": item["scope"], "depth": item["depth"],
                    "goal": rows[0]["data"]["goal"], "files": item["scope"]["files"],
                    "context": context_for(rows, item, fid), "allowed_tools": tools,
                    "review_fields": list(FACETS[item["depth"]]),
                    "completion": item["expected_result"], "token_limit": COST, "timeout_seconds": 60,
                    "restrictions": "Somente artefatos autorizados. Sem rede ou execução do alvo."}
            decision = j.add(audit, "Decision", {"reason": why, "considered": len(options)},
                             asset=key, parent=fid or item["test_id"])
            tid = j.add(audit, "Task", data, asset=key, worker=worker, parent=decision)
            task = {"id": tid, "asset": key, "worker": worker}
            move(j, audit, task, "PENDING", why)
            if spec["approval_required"]:
                move(j, audit, task, "APPROVAL_REQUIRED", "Exige decisão individual.")
            else:
                move(j, audit, task, "APPROVED", "Leitura já autorizada.")
                move(j, audit, task, "RUNNING", "Atribuição entregue.")
            if purpose == "analysis":
                j.add(audit, "Treatment", {"status": "UNDER_ANALYSIS"}, parent=fid, asset=key, task=tid)
            if purpose == "assessment" and item.get("hypothesis_id"):
                j.add(audit, "Investigation", {"status": "TESTING"}, parent=item["hypothesis_id"], asset=key, task=tid)
            return dict(data, task=tid, worker=worker, asset=key,
                        status="APPROVAL_REQUIRED" if spec["approval_required"] else "RUNNING")
    if rows[-1]["kind"] != "Decision" or rows[-1]["data"].get("reason") != reason:
        j.add(audit, "Decision", {"reason": reason, "considered": len(options)})
    return {"task": None, "reason": reason, "pending": len(options)}
