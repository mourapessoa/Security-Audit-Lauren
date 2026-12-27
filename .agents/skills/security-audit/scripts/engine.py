"""Intelligence Engine: uma transação por mensagem do supervisor."""
import argparse
from hashlib import sha256
import json
import sqlite3
import sys

from adapters import run_adapter, PROGRAM
from distributed import behavior, simulate
from controls import verify
from contracts import regression_source
from workload import run_workload
from graphlib import TopologicalSorter
from evidence import submit
from memory import Journal, canonical, digest, note, one, require, short
from observability import dashboard, evidence_index, matrix, metrics, reports
from planner import current_limits, adapt, define_tests, limits, plan, scope_item, scopes
from checklist import checklist, progress
from analysis import hypotheses, correlate, scenarios, suggest_scenarios
from providers import packet, response
from state_machine import (TERMINAL, active_task, assigned, move, task_states, change_treatment, gate, phase,
                           results, stage, transition, treatment)


def authorize(raw):
    require(raw.get("authorized") is True, "Falta autorização explícita do operador.")
    return note(raw["authorization_ref"])


def define_assets(j, audit, data, previous):
    require(isinstance(data, list) and 0 < len(data) <= 1000, "Defina de 1 a 1000 ativos autorizados.")
    for item in data:
        spec = scope_item(item)
        key = spec["key"]
        if key in previous:
            require(previous[key] == spec, "Use uma auditoria distinta para redefinir o mesmo ativo.")
            continue
        require(all((a["kind"], a["identity"]) != (spec["kind"], spec["identity"]) for a in previous.values()),
                "Ativo já registrado com outro identificador.")
        j.add(audit, "Asset", spec, asset=key)
        define_tests(j, audit, spec)
        previous[key] = spec
    graph = {k: a["depends_on"] for k, a in previous.items()}
    require(all(set(v) <= previous.keys() for v in graph.values()), "Dependência fora do escopo.")
    TopologicalSorter(graph).prepare()


def same_scope(rows, other):
    def signature(events):
        return {a: (s["kind"], s["identity"], s["tenant"], s["files"], s["checks"]) for a, s in scopes(events).items()}
    require(other and signature(rows) == signature(other), "Compartilhamento exige o mesmo escopo autorizado.")


def advance(j, audit, rows, reason):
    require(len(assigned(rows)) == len(results(rows)), "Conclua a atribuição ativa.")
    if stage(rows) == "ASSESSMENT":
        require(all(i["status"] not in ("PENDING", "IN_PROGRESS") for i in checklist(rows).values()),
                "Ainda há controles pendentes.")
        j.add(audit, "Decision", {"reason": "Avaliação registrada. Preservar a cobertura e tratar os achados."})
        snapshot = j.add(audit, "AssessmentReport", reports(j.rows(audit), reason))
        if treatment(rows):
            return {"state": "open", "phase": "FINDING_REMEDIATION", "assessment_report": snapshot}
    require(set(treatment(rows).values()) <= TERMINAL, "Há tratamentos pendentes.")
    j.add(audit, "Decision", {"reason": reason})
    j.add(audit, "State", {"state": "closed", "reason": reason})
    report = j.add(audit, "Report", reports(j.rows(audit), reason))
    return {"state": "closed", "report": report}


def execute(j, audit, op, raw):
    rows = j.rows(audit)
    if op == "init":
        require(not rows, "ID de auditoria já utilizado.")
        ref = authorize(raw)
        goal, architecture = note(raw["goal"]), note(raw["architecture"])
        j.add(audit, "Audit", {"goal": goal, "architecture": architecture, "authorization_ref": ref,
                               "state": "open", "limits": limits(raw.get("limits", {}))})
        define_assets(j, audit, raw["assets"], {})
        if raw.get("reuse"):
            previous = j.rows(short(raw["reuse"]))
            require(raw["reuse"] != audit, "Auditoria de origem inválida.")
            same_scope(j.rows(audit), previous)
            for e in previous:
                if e["kind"] in ("Finding", "Observation"):
                    j.add(audit, "Observation", {"source_audit": raw["reuse"], "source_event": e["id"],
                          "summary": e["data"].get("title") or e["data"]["summary"], "confidence": "hypothesis"},
                          asset=e["asset"])
        return {"audit": audit, "state": "open"}
    state = phase(rows)
    if op == "matrix":
        return matrix(rows)
    if op == "dashboard":
        return dashboard(rows)
    if op == "evidence":
        return evidence_index(rows)
    if op == "replay":
        seq = raw.get("through", rows[-1]["seq"])
        require(type(seq) is int and any(e["seq"] == seq for e in rows), "Checkpoint ausente nesta auditoria.")
        snapshot = [e for e in rows if e["seq"] <= seq]
        require(any(e["kind"] == "Test" for e in snapshot), "Escolha um checkpoint após a criação do checklist.")
        return {"through": seq, "metrics": metrics(snapshot), "entries": len(snapshot)}
    if op == "inventory":
        return scopes(rows)
    if op == "behavior":
        return behavior(rows)
    if op == "checklist":
        return progress(rows)
    if op == "scenarios":
        return scenarios(rows)
    if op == "hypotheses":
        return hypotheses(rows)
    if op == "metrics":
        return metrics(rows)
    if op == "assessment-report":
        saved = [e for e in rows if e["kind"] == "AssessmentReport"]
        require(saved, "Avaliação ainda em andamento.")
        return saved[-1]["data"]
    if op == "report":
        saved = [e for e in rows if e["kind"] == "Report"]
        return saved[-1]["data"] if state == "closed" and saved else reports(rows)
    if op == "history":
        if set(raw) == {"finding"}:
            origin = one(raw["finding"], {e["id"] for e in rows if e["kind"] == "Finding"})
            history = [e for e in rows if e["id"] == origin or
                       (e["kind"] in ("Validation", "RetestRequest", "FindingLink", "Treatment") and e["parent"] == origin)
                       or (e["kind"] == "Scenario" and origin in e["data"]["related_findings"])]
            ids = {eid for event in history for eid in event["data"].get("evidence", [])}
            return [e for e in rows if e["id"] in ids or e in history]
        allowed = {"asset", "kind", "task", "worker", "parent", "id"}
        require(set(raw) <= allowed, "Filtro desconhecido.")
        return j.rows(audit, **raw)
    if op == "compare":
        other = j.rows(short(raw["previous"]))
        same_scope(rows, other)
        return {"previous": metrics(other), "current": metrics(rows)}
    if op in ("pause", "resume"):
        return transition(j, audit, rows, op, raw["reason"], authorize(raw))
    require(state == "open", "Auditoria pausada ou encerrada.")
    if op == "budget":
        data = {"limits": limits(raw["limits"]), "reference": authorize(raw)}
        j.add(audit, "Budget", data)
        return data
    if op == "correlate":
        scenario = correlate(j, audit, rows, raw)
        return scenario
    if op == "treat":
        return change_treatment(j, audit, rows, raw, authorize(raw))
    if op == "extend":
        require(stage(rows) == "ASSESSMENT", "A fase de avaliação foi encerrada.")
        ref = authorize(raw)
        require(not any(t["id"] not in results(rows) for t in assigned(rows)), "Aguarde tarefas ativas.")
        define_assets(j, audit, raw["assets"], scopes(rows))
        return {"decision": j.add(audit, "ScopeApproval", {"reference": ref})}
    if op == "gate":
        return gate(j, audit, raw["operation"], raw, asset=one(raw["asset"], scopes(rows)))
    if op == "plan":
        if stage(rows) == "ASSESSMENT":
            if all(t["status"] not in ("PENDING", "IN_PROGRESS") for t in checklist(rows).values()):
                return advance(j, audit, rows, "Fim do checklist. Consulte as limitações por controle.")
        elif set(treatment(rows).values()) <= TERMINAL:
            return advance(j, audit, rows, "Decisões individuais registradas.")
        return plan(j, audit, rows)
    if op == "finish":
        reason = note(raw["reason"])
        for item in checklist(rows).values():
            if item["status"] == "PENDING":
                require("profile" not in item, "Registre cada item estendido individualmente.")
                require(raw.get("accept_gaps") is True, "Ainda há controles pendentes.")
                j.add(audit, "Blocked", {"reason": reason, "reference": authorize(raw)},
                      parent=item["test_id"], asset=item["asset"])
                if item.get("hypothesis_id"):
                    j.add(audit, "Investigation", {"status": "DEFERRED", "next_action": reason},
                          parent=item["hypothesis_id"], asset=item["asset"])
        return advance(j, audit, j.rows(audit), reason)
    if op == "retest":
        ref = authorize(raw)
        fid = one(raw["finding"], treatment(rows))
        require(stage(rows) == "FINDING_REMEDIATION", "Aguarde a fase de tratamento.")
        change = note(raw["change"])
        events = [e for e in rows if e["parent"] == fid]
        for e in events:
            if e["kind"] == "RetestRequest" and e["data"]["change"] == change:
                return {"request": e["id"]}
        last = next(e for e in reversed(events) if e["kind"] == "Treatment")
        require(last["data"]["status"] == "FIXED" and last["data"]["change"] == change,
                "Documente a correção e a regressão antes do reteste.")
        request = j.add(audit, "RetestRequest", {"change": change, "reference": ref},
                        asset=last["asset"], parent=fid)
        j.add(audit, "Treatment", {"status": "RETEST_REQUIRED"}, parent=fid, asset=last["asset"])
        return {"request": request}
    if op == "retry":
        ref = authorize(raw)
        tid = one(raw["task"], task_states(rows))
        require(stage(rows) == "ASSESSMENT" and task_states(rows)[tid] in ("FAILED", "BLOCKED", "CANCELLED"),
                "Refaça apenas avaliações interrompidas.")
        original = next(e for e in assigned(rows) if e["id"] == tid)
        test_id = original["data"]["test_id"]
        attempts = [e for e in assigned(rows) if e["data"]["test_id"] == test_id]
        require(len(attempts) < 3 and attempts[-1]["id"] == tid and checklist(rows)[test_id]["status"] == "BLOCKED",
                "Tentativa obsoleta ou limite atingido.")
        j.add(audit, "Retry", {"reason": note(raw["reason"]), "reference": ref}, parent=test_id, task=tid)
        return {"test_id": test_id, "status": "PENDING"}
    if op in ("approve", "cancel", "fail"):
        task = active_task(rows, raw["task"], raw["worker"], pending=True)
        if op == "approve":
            require(task_states(rows)[task["id"]] == "APPROVAL_REQUIRED", "Aprovação não solicitada.")
            move(j, audit, task, "APPROVED", authorize(raw))
            move(j, audit, task, "RUNNING", "Aprovação concedida.")
            return {"status": "RUNNING"}
        reason = note(raw["reason"])
        status = "CANCELLED" if op == "cancel" else "FAILED"
        move(j, audit, task, status, reason)
        if task["data"]["finding"]:
            j.add(audit, "Treatment", {"status": "VALIDATION_REQUIRED", "reason": reason},
                  parent=task["data"]["finding"], asset=task["asset"])
        item = checklist(rows)[task["data"]["test_id"]]
        if item.get("hypothesis_id") and task["data"]["purpose"] == "assessment":
            j.add(audit, "Investigation", {"status": "INCONCLUSIVE", "next_action": reason},
                  parent=item["hypothesis_id"], asset=task["asset"])
        j.add(audit, "Result", {"outcome":"blocked", "summary":status, "limitation":reason, "confidence":"low",
              "recommendation":"Avaliar nova tentativa.", "findings":[], "evidence":[], "severity":None,
              "submission":None, "test_id":task["data"]["test_id"]}, task=task["id"], asset=task["asset"], worker=task["worker"])
        return {"status": status}
    if op == "submit":
        output = response(raw)
        done = results(rows).get(raw["task"])
        if done:
            require(done["worker"] == raw["worker"] and done["data"]["submission"] == digest(output),
                    "Tarefa já encerrada com outro resultado.")
            return {"result": done["id"], "evidence": done["data"]["evidence"],
                    "findings": done["data"]["findings"]}
    task = active_task(rows, raw["task"], raw["worker"])
    if op == "heartbeat":
        return {"heartbeat": j.add(audit, "Heartbeat", {}, task=task["id"], worker=task["worker"], asset=task["asset"])}
    if op == "packet":
        return packet(task, rows)
    if op == "submit":
        receipt = submit(j, audit, rows, task, output)
        move(j, audit, task, "BLOCKED" if output["outcome"] == "blocked" else "COMPLETED", output["summary"])
        adapt(j, audit, j.rows(audit), task, output, receipt)
        if receipt["findings"]:
            suggest_scenarios(j, audit, j.rows(audit))
        return receipt
    if op in ("simulate", "scan", "verify", "regression"):
        count = sum(e["kind"] in ("ToolExecution", "Simulation") for e in rows)
        budget = current_limits(rows)["operations"]
    if op == "regression":
        one("regression", task["data"]["allowed_tools"])
        check = task["data"]["check"]
        runs = [e for e in rows if e["task"] == task["id"] and e["kind"] == "ToolExecution"]
        tests = {e["data"]["input_sha256"]: e["id"] for e in runs if e["data"]["adapter"] == "verify"}
        before, after = raw["before"], raw["after"]
        sources = [tests[one(digest(sample), tests)] for sample in (before, after)]
        prior = next((e for e in runs if e["data"].get("sources") == sources), None)
        require(prior or count < budget, "Orçamento de operações esgotado.")
        anchor = {"asset": task["asset"], "task": task["id"], "worker": task["worker"]}
        if not prior:
            gate(j, audit, "regression", {}, **anchor)
        source = regression_source(check, before, after)
        data = {"adapter": "regression", "status": "generated", "sources": sources,
                "source_sha256": sha256(source.encode()).hexdigest()}
        if prior:
            require(prior["data"] == data, "O modelo de regressão mudou. Revise a versão da skill.")
        ref = prior["id"] if prior else j.add(audit, "ToolExecution", data, **anchor)
        return {"execution": ref, **data, "source": source}
    if op == "verify":
        one("verify", task["data"]["allowed_tools"])
        prior = [e for e in rows if e["kind"] == "ToolExecution" and e["task"] == task["id"] and e["data"]["adapter"] == "verify"]
        signature = digest(raw["sample"])
        for e in prior:
            if e["data"]["input_sha256"] == signature:
                return {"execution": e["id"], **e["data"]}
        require(count < budget, "Orçamento de operações esgotado.")
        anchor = {"asset": task["asset"], "task": task["id"], "worker": task["worker"]}
        gate(j, audit, "verify", {}, **anchor)
        result = verify(task["data"]["check"], raw["sample"])
        status = "signal" if result["violations"] else "incomplete" if result["missing"] else "completed"
        result.update(adapter="verify", input_sha256=signature, status=status)
        eid = j.add(audit, "ToolExecution", result, **anchor)
        return {"execution": eid, **result}
    if op == "simulate":
        one("simulate", task["data"]["allowed_tools"])
        model = raw["model"]
        signature = digest(model)
        for prior in rows:
            if (prior["kind"] == "Simulation" and prior["task"] == task["id"]
                    and prior["data"].get("input_sha256") == signature):
                return {"simulation": prior["id"], **prior["data"]}
        require(count < budget, "Orçamento de operações esgotado.")
        anchor = {"asset": task["asset"], "task": task["id"], "worker": task["worker"]}
        gate(j, audit, "simulate", {}, **anchor)
        if model.get("mode") == "workload":
            result = run_workload(model)
        else:
            result = simulate(model)
        result["input_sha256"] = signature
        eid = j.add(audit, "Simulation", result, **anchor)
        return {"simulation": eid, **result}
    if op == "scan":
        adapter = one(raw["adapter"], set(task["data"]["allowed_tools"]) & PROGRAM.keys())
        prior = [e for e in rows if e["kind"] == "ToolExecution" and e["task"] == task["id"] and e["data"]["adapter"] == adapter]
        if prior:
            return prior[0]["data"]
        require(count < budget, "Orçamento de operações esgotado.")
        decision = gate(j, audit, adapter, {}, asset=task["asset"], task=task["id"], worker=task["worker"])
        require(decision["category"] == 1, "Adaptador fora do catálogo local.")
        try:
            result = run_adapter(adapter, j.project, task["data"]["files"])
        except (ValueError, OSError) as e:
            result = {"status": "error", "reason": str(e) if isinstance(e, ValueError) else "Falha de isolamento ou de leitura."}
        result["adapter"] = adapter
        j.add(audit, "ToolExecution", result, asset=task["asset"], task=task["id"], worker=task["worker"])
        return result
    raise ValueError("Operação desconhecida.")


def main():
    parser = argparse.ArgumentParser(description="Security Intelligence Engine. Entrada JSON por stdin. Saída JSON ou relatório Markdown.")
    parser.add_argument("action", choices="init extend plan packet submit scan pause resume gate retest metrics history compare report finish budget checklist hypotheses correlate scenarios treat assessment-report simulate behavior verify regression approve cancel fail retry heartbeat inventory matrix dashboard evidence replay".split())
    parser.add_argument("--state", required=True, help="Diretório privado de estado fora do projeto")
    parser.add_argument("--project", required=True, help="Raiz do projeto autorizado")
    parser.add_argument("--audit", required=True, help="ID curto da auditoria")
    parser.add_argument("--format", choices=("json", "executive", "technical"), default="json")
    # Interfaces Bash usam apenas estes campos tipados para o despacho do adaptador.
    parser.add_argument("--task")
    parser.add_argument("--worker")
    parser.add_argument("--adapter", choices=("dependency-audit", "secrets-audit", "static-analysis"))
    args = parser.parse_args()
    try:
        require(args.format == "json" or args.action in ("report", "assessment-report"), "Formato Markdown disponível para report.")
        if args.adapter or args.task or args.worker:
            require(args.action == "scan" and all((args.adapter, args.task, args.worker)), "Informe adaptador, tarefa e Worker.")
            raw = {"adapter": args.adapter, "task": args.task, "worker": args.worker}
        else:
            buf = b"" if sys.stdin.isatty() else sys.stdin.buffer.read(131073)
            require(len(buf) <= 131072, "Mensagem excede 128 KiB.")
            raw = json.loads(buf or b"{}")
        require(isinstance(raw, dict), "Entrada deve ser um objeto JSON.")
        audit = short(args.audit)
        if args.action == "init":
            authorize(raw)
        j = Journal(args.state, args.project, create=args.action == "init")
        try:
            with j.db:
                j.db.execute("BEGIN IMMEDIATE")
                result = execute(j, audit, args.action, raw)
        finally:
            j.db.close()
        print(canonical(result) if args.format == "json" else result[args.format])
        return 2 if args.action == "scan" and result["status"] in ("error", "timeout", "unavailable") else 0
    except (ValueError, TypeError, KeyError, AttributeError, IndexError, sqlite3.Error, OSError) as exc:
        # Erros de parsing podem conter fragmentos da entrada. Só exibir diagnósticos controlados.
        msg = str(exc) if type(exc) is ValueError and len(exc.args) == 1 and str(exc).endswith(".") else "Confira os campos, permissões e o formato da entrada."
        print("Operação recusada. " + msg, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
