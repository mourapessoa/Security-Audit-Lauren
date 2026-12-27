"""Transições de auditoria e de atribuições. O coordenador é o único escritor operacional."""
from memory import RUNTIME, note, one, require

TERMINAL = set(RUNTIME["terminal"])
TRANSITIONS = RUNTIME["transitions"]


def assigned(rows):
    return [e for e in rows if e["kind"] == "Task"]


def results(rows):
    return {e["task"]: e for e in rows if e["kind"] == "Result"}


def phase(rows):
    states = [e["data"]["state"] for e in rows if e["kind"] in ("Audit", "State")]
    require(states, "Auditoria desconhecida neste projeto.")
    return states[-1]


def stage(rows):
    return "FINDING_REMEDIATION" if any(e["kind"] == "AssessmentReport" for e in rows) else "ASSESSMENT"


def finding_status(rows):
    statuses = {}
    for e in rows:
        if e["kind"] == "Finding":
            statuses[e["id"]] = e["data"]["status"]
        elif e["kind"] == "FindingLink" and e["data"]["status"] == "confirmed":
            statuses[e["parent"]] = "confirmed"
        elif e["kind"] == "Validation":
            status = e["data"]["status"]
            # Uma tentativa inconclusiva preserva o último diagnóstico comprovado.
            if status != "unvalidated" or statuses[e["parent"]] in ("hypothesis", "suspected"):
                statuses[e["parent"]] = status
    return statuses


def treatment(rows):
    states = {}
    for e in rows:
        if e["kind"] == "Finding":
            states[e["id"]] = "FALSE_POSITIVE" if e["data"]["status"] == "false-positive" else "OPEN"
        elif e["kind"] == "FindingLink" and e["data"]["status"] == "confirmed":
            if states[e["parent"]] == "FALSE_POSITIVE":
                states[e["parent"]] = "OPEN"
        elif e["kind"] == "Treatment":
            states[e["parent"]] = e["data"]["status"]
    return states


def change_treatment(j, audit, rows, raw, reference):
    require(stage(rows) == "FINDING_REMEDIATION", "Conclua o checklist antes de tratar achados.")
    states = treatment(rows)
    fid = one(raw["finding"], states)
    current = states[fid]
    target = one(raw["status"], TRANSITIONS.get(current, set()))
    finding = next(e for e in rows if e["id"] == fid)
    data = {"status": target, "reason": note(raw["reason"]), "reference": reference}
    if target == "REMEDIATING":
        # A autorização de leitura e o pedido de aprovação não são decisões de correção.
        previous = {e["data"]["authorization_ref"] for e in rows if e["kind"] == "Audit"}
        previous.update(e["data"]["reference"] for e in rows if e["kind"] == "Treatment"
                        and e["data"]["status"] in ("APPROVAL_REQUIRED", "REMEDIATING"))
        require(reference not in previous, "Informe uma aprovação nova e específica para esta correção.")
        gate(j, audit, "remediation", {"decision": "approved", "reference": reference},
             asset=finding["asset"], parent=fid)
    if target == "FIXED":
        data["change"] = note(raw["change"])
        data["regression"] = note(raw["regression"])
    j.add(audit, "Treatment", data, parent=fid, asset=finding["asset"])
    return {"finding": fid, "status": target}


def active_task(rows, task_id, worker, *, pending=False):
    require(phase(rows) == "open", "Auditoria fechada ou pausada.")
    match = next((t for t in assigned(rows) if t["id"] == task_id and t["worker"] == worker), None)
    require(match is not None and task_id not in results(rows), "Tarefa indisponível para este Worker.")
    require(pending or task_states(rows)[task_id] == "RUNNING", "Tarefa aguardando aprovação.")
    return match


def transition(j, audit, rows, operation, reason, reference):
    current = phase(rows)
    states = {"pause": (("open",), "paused"), "resume": (("paused", "closed"), "open")}
    allowed, target = states[operation]
    require(current in allowed, "Transição inválida.")
    j.add(audit, "State", {"state": target, "reason": note(reason), "reference": reference})
    return {"state": target}


def gate(j, audit, op, request, **anchor):
    # O catálogo é fechado. A aprovação registra decisão humana e não transforma atividade externa em comando.
    local = {"review", "verify", "regression", "simulate", "static-analysis", "dependency-audit", "secrets-audit", "review-cve-record"}
    approval = {"remediation", "installation"}
    blocked = {"active-recon", "port-scan", "dynamic-test", "endpoint-automation", "pentest",
               "production-access", "customer-data", "credential-disclosure", "external-test"}
    category = 1 if op in local else 2 if op in approval else 3
    verdict = {1: "local-only", 2: "requires-operator", 3: "blocked"}[category]
    data = {"operation": op if op in local | approval | blocked else "outside-allowlist",
            "category": category, "verdict": verdict}
    if request.get("decision") is not None:
        require(category == 2 and request["decision"] in ("approved", "denied"), "Aprovação inválida.")
        require(op != "remediation" or anchor.get("parent"), "Use treat para uma decisão de correção por achado.")
        data.update(operator_decision=request["decision"], reference=note(request["reference"]))
    j.add(audit, "Gate", data, **anchor)
    return data

TASK_TRANSITIONS = RUNTIME["task_transitions"]


def task_states(rows):
    return {e["task"]: e["data"]["status"] for e in rows if e["kind"] == "TaskState"}


def move(j, audit, task, status, reason):
    events = j.rows(audit, task=task["id"], kind="TaskState")
    current = events[-1]["data"]["status"] if events else None
    allowed = TASK_TRANSITIONS.get(current, set()) if current else {"PENDING"}
    one(status, allowed)
    j.add(audit, "TaskState", {"status": status, "reason": note(reason)},
          task=task["id"], asset=task["asset"], worker=task["worker"])
