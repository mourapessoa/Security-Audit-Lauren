"""Consultas e relatórios só leem o histórico. O fechamento guarda ambas as versões entregues."""
from collections import Counter

from datetime import datetime
from analysis import hypotheses, scenarios
from checklist import SEVERITIES, catalog, progress
from planner import COST, current_limits, scopes
from state_machine import finding_status
from state_machine import assigned, phase, results, stage, task_states, treatment


def coverage(rows):
    checks = {key: {} for key in scopes(rows)}
    states = finding_status(rows)
    for item in progress(rows)["tests"].values():
        code = item["check"]
        if "hypothesis_id" in item or "language_review" in item:
            code += "/" + item["test_id"]
        checks[item["asset"]][code] = item["status"]
    assets = {}
    for key, controls in checks.items():
        statuses = {states[e["id"]] for e in rows if e["kind"] == "Finding" and e["asset"] == key}
        values = set(controls.values())
        if statuses & {"confirmed", "still-vulnerable", "partial"}:
            state = "Vulnerabilidade encontrada"
        elif values & {"BLOCKED", "NEEDS_REVIEW"} or statuses & {"suspected", "hypothesis", "unvalidated"}:
            state = "Necessita validação"
        elif values == {"PENDING"}:
            state = "Identificado" if scopes(rows)[key]["confidence"] == "observed" else "Não analisado"
        elif values & {"PENDING", "IN_PROGRESS"}:
            state = "Em análise"
        elif values == {"NOT_APPLICABLE"}:
            state = "Não aplicável"
        else:
            state = "Corrigido" if "fixed" in statuses else "Análise concluída"
        assets[key] = state
    return {"assets": assets, "checks": checks}


def metrics(rows):
    tasks, done = assigned(rows), results(rows)
    tests = progress(rows)
    del tests["tests"]
    elapsed = (datetime.fromisoformat(rows[-1]["stamp"]) - datetime.fromisoformat(rows[0]["stamp"])).total_seconds()
    treatments = treatment(rows)
    active = [t["worker"] for t in tasks if t["id"] not in done]
    tools = [e["data"] for e in rows if e["kind"] == "ToolExecution"]
    simulations = [e["data"] for e in rows if e["kind"] == "Simulation"]
    limits = current_limits(rows)
    return {"state": phase(rows), "phase": stage(rows), "tasks": len(tasks), "finished": len(done),
            "in_flight": len(active), "active_workers": active, "elapsed_s": elapsed,
            "queue_pending": tests["counts"]["PENDING"], "backpressure": bool(tests["counts"]["PENDING"] and len(active) >= limits["parallel"]),
            "completion": tests["processed"] / tests["total"], "tasks_per_second": len(done) / elapsed if elapsed else None,
            "cycles": len(tasks), "tokens_reserved": len(tasks) * COST, "limits": limits,
            "by_worker": dict(Counter(t["worker"] for t in tasks)), "evidence": sum(e["kind"] == "Evidence" for e in rows),
            "adapter_results": dict(Counter(t["status"] for t in tools)), "operations": len(tools) + len(simulations),
            "simulated_retries": sum(s.get("retries", 0) for s in simulations),
            "assessment": tests, "remediation": treatments, "remediation_counts": dict(Counter(treatments.values())),
            "hypotheses": dict(Counter(h["status"] for h in hypotheses(rows).values())),
            "scenarios": len(scenarios(rows)), "coverage": coverage(rows),
            "language_reviews": [dict(e["data"], review_id=e["parent"]) for e in rows if e["kind"] == "ReviewEnd"]}


def reports(rows, reason=""):
    goal = rows[0]["data"]["goal"]
    cov = coverage(rows)
    states = finding_status(rows)
    reviewed_severity = {e["parent"]: e["data"]["severity"] for e in rows
                         if e["kind"] == "Validation" and e["data"]["status"] == "confirmed"}
    findings = [dict(e, data=dict(e["data"], severity=reviewed_severity.get(e["id"], e["data"]["severity"])))
                for e in rows if e["kind"] == "Finding"]
    unresolved = [f for f in findings if states[f["id"]] in ("confirmed", "still-vulnerable", "partial")]
    unresolved.sort(key=lambda e: SEVERITIES.index(e["data"]["severity"]))
    counts = Counter(f["data"]["severity"] for f in unresolved)
    tests = progress(rows)
    reviewed, applicable = tests["reviewed"], tests["applicable"]
    counts_by_test = tests["counts"]
    treatments = treatment(rows)
    work = Counter(treatments.values())
    types = Counter(f["data"]["classification"] for f in unresolved)
    executive = ["# Relatório executivo", "", goal, "", f"Arquitetura declarada · {rows[0]['data']['architecture']}",
                 f"Risco observado · {unresolved[0]['data']['severity'] if unresolved else 'sem achado confirmado em aberto'}",
                 f"Achados confirmados em aberto · {len(unresolved)}",
                 "Severidades em aberto · " + ", ".join(f"{s} {counts[s]}" for s in SEVERITIES),
                 f"Controles avaliados com conclusão · {reviewed}/{applicable} aplicáveis. Não aplicáveis · {counts_by_test['NOT_APPLICABLE']}",
                 "", "## Prioridades de correção", ""]
    executive.extend(f"- {f['asset']} · {f['data']['title']} · {f['data']['fix']}" for f in unresolved)
    if not unresolved:
        executive.append("Nenhuma correção priorizada por achado confirmado nesta amostra.")
    executive.extend(["", "## Cobertura por ativo", ""] + [f"- {k} · {v}" for k, v in cov["assets"].items()])
    executive.extend(["", "## Avaliação inicial", "",
                      f"- Processados · {tests['processed']}/{tests['total']}",
                      "- " + ", ".join(f"{s} {n}" for s, n in counts_by_test.items()),
                      f"- Evidências registradas · {sum(e['kind'] == 'Evidence' for e in rows)}",
                      "- Classes em aberto · " + (", ".join(f"{s} {n}" for s, n in types.items()) or "nenhuma"),
                      "", "## Tratamento individual", "",
                      f"- Correções registradas · {work['FIXED'] + work['RETEST_REQUIRED'] + work['VERIFIED']}",
                      f"- Verificados · {work['VERIFIED']} · Falsos positivos · {work['FALSE_POSITIVE']}",
                      f"- Riscos aceitos · {work['ACCEPTED_RISK']} · Adiados · {work['DEFERRED']}",
                      f"- Aguardam aprovação · {work['APPROVAL_REQUIRED']}",
                      "- Estados · " + (", ".join(f"{k} {v}" for k, v in work.items()) or "sem achados")])
    tech = ["# Relatório técnico", "", goal, "", "## Achados e validações", ""]
    by_id = {e["id"]: e for e in rows}
    for f in findings:
        d = f["data"]
        tech.extend([f"### {d['title']}", "", f"- ID e ativo · {f['id']} · {f['asset']}",
                     f"- Origem · {d['test_id']} · {d['classification']} · {d['confidence']}",
                     f"- Descrição · {d['description']} · {treatments[f['id']]}",
                     f"- Severidade e situação · {d['severity']} · {states[f['id']]}",
                     f"- Localização · {d['location']}", f"- Worker e tarefa · {f['worker']} · {f['task']}",
                     f"- Impacto · {d['impact']}", f"- Correção · {d['fix']}"])
        cvss = d["cvss"]
        tech.append(f"- CVSS 4.0 · {cvss['score']} · {cvss['vector']} · {cvss['source']}" if cvss else "- CVSS · não informado")
        for eid in d["evidence"]:
            e = by_id[eid]
            tech.append(f"- Evidência {eid} · {e['data']['tool']} · {e['data']['artifact']} · {e['data']['result']}")
        for e in rows:
            if e["kind"] == "FindingLink" and e["parent"] == f["id"]:
                tech.append(f"- Teste relacionado · {e['data']['test_id']} · {', '.join(e['data']['evidence'])}")
            if e["kind"] == "Validation" and e["parent"] == f["id"]:
                if "root_cause" in e["data"]:
                    tech.append(f"- Causa · {e['data']['root_cause']} · {e['data']['recommendation']}")
                tech.append(f"- Revalidação {e['stamp']} · {e['data']['status']} · {e['data']['comparison']} · {', '.join(e['data']['evidence'])}")
        tech.append("")
    if not findings:
        tech.append("Nenhum achado registrado.")
    tech.extend(["", "## Checklist e evidências", ""])
    for item in tests["tests"].values():
        tech.append(f"- [{item['status']}] {item['test_id']} · {item['asset']} · {item['check']} · "
                    f"{item['actual_result'] or item['notes']} · {item['next_action']} · {', '.join(item['evidence_ids'])}")
    completions = [e for e in rows if e["kind"] == "Completion"]
    if completions:
        tech.extend(["", "## Etapas de implementação", ""])
        for record in completions:
            for step in record["data"]["steps"]:
                tech.append(f"- {step['file']} · {step['topic']} · {step['state']} · {record['parent']}")
                tech.append(f"  - Esperado · {step['expected']}")
                tech.append(f"  - Observado · {step['observed']} · {step.get('evidence_id', 'sem sinal vinculado')}")
        for end in (e["data"] for e in rows if e["kind"] == "ReviewEnd"):
            tech.append(f"- {end['rounds']} passagens · {end['refinements']} refinamentos · {end['reason']}")
    for report in (executive, tech):
        report.extend(["", "## Controles organizacionais", ""])
        for item in tests["tests"].values():
            if item.get("control_state"):
                report.append(f"- {item['asset']} · {item['check']} · {item['control_state']} · {item['sample']}")
        report.extend(["", "## Cenários relacionados", ""])
        for s in scenarios(rows).values():
            report.append(f"- {s['title']} · {s['validation_status']} · {s['risk_level']} · {s['description']}")
            report.append(f"  - Potencial · {s['potential_impact']} · Observado · {s['observed_impact'] or 'sem comprovação conjunta'}")
            if s.get("review_required"):
                report.append("  - Condições alteradas após validação. Reavaliar o impacto residual.")
            report.append(f"  - Recomendações · {s['recommendations']}")
            if report is tech:
                for condition in s["attack_path"]:
                    report.append(f"  - {condition['asset']} · {condition['finding']} · {', '.join(condition['evidence_ids'])}")
                report.append(f"  - Evidências do cenário · {', '.join(s['evidence_ids'])}")
    tech.extend(["", "## Histórico de execução", ""])
    for e in rows:
        if e["kind"] in ("Report",):
            continue
        d = e["data"]
        label = next((str(d[k]) for k in ("reason", "summary", "result", "why", "status", "operation", "state", "title") if k in d), "")
        tech.append(f"- {e['stamp']} · {e['kind']} · {e['id']} · {e['asset']} {e['worker']} {e['task']} · {label}")
    gaps = [f"{t['asset']} / {t['check']} · {t['status']} · {t['notes']} · {t['next_action']}"
            for t in tests["tests"].values() if t["status"] in ("PENDING", "IN_PROGRESS", "NEEDS_REVIEW", "BLOCKED")]
    gaps.extend(e["data"]["limitation"] for e in rows if e["kind"] == "Result")
    gaps.extend(f"{e['asset']} · {e['data']['remaining']} refinamentos não agendados. {e['data']['reason']}"
                for e in rows if e["kind"] == "ReviewEnd" and e["data"]["remaining"])
    gaps.extend(f"{e['asset']} · {e['data']['adapter']} · {e['data']['status']}"
                for e in rows if e["kind"] == "ToolExecution" and e["data"]["status"] in ("error", "timeout", "unavailable"))
    for report in (executive, tech):
        report.extend(["", "## Limites e pendências", ""] + ["- " + s for s in dict.fromkeys(gaps)])
        if reason:
            report.extend(["", "Encerramento · " + reason])
    return {"executive": "\n".join(executive), "technical": "\n".join(tech)}


def matrix(rows):
    """Separa critérios catalogados, seleção do FDE e cobertura comprovada."""
    items = list(progress(rows)["tests"].values())
    states = finding_status(rows)
    output = {}
    for control, spec in catalog().items():
        selected = [t for t in items if t.get("base", t["check"]) == control]
        applicable = [t for t in selected if t["status"] != "NOT_APPLICABLE"]
        proven = [t for t in applicable if t["status"] in ("PASSED", "FAILED") and t["evidence_ids"]]
        output[control] = {"category": control.partition(".")[0], "subcategory": spec["title"],
            "assets": sorted({t["asset"] for t in applicable}), "tests": [t["test_id"] for t in selected],
            "executed": [t["test_id"] for t in selected if t["status"] in ("PASSED","FAILED","NEEDS_REVIEW")],
            "missing": [t["test_id"] for t in applicable if t not in proven],
            "confirmed": sorted({fid for t in applicable for fid in t["finding_ids"]
                                 if states[fid] in ("confirmed","partial","still-vulnerable")}),
            "evidence": [eid for t in selected for eid in t["evidence_ids"]],
            "coverage": len(proven) / len(applicable) if applicable else None,
            "limitations": sorted({t["notes"] for t in selected if t["notes"]}),
            "scope": "selected" if selected else "not-assessed"}
    return output


def dashboard(rows):
    m = metrics(rows)
    subjects = scopes(rows)
    evidence_assets = {e["asset"] for e in rows if e["kind"] == "Evidence"}
    tested = {e["asset"] for e in rows if e["kind"] == "Result" and e["data"]["outcome"] in ("approved","issue")}
    endpoints = {k for k, spec in subjects.items() if spec["kind"] == "endpoint"}
    matrix_view = matrix(rows)
    status = task_states(rows)
    done = results(rows)
    executions = []
    events_by_task = {}
    for row in rows:
        if row["task"]:
            events_by_task.setdefault(row["task"], []).append(row["id"])
    for task in assigned(rows):
        tid = task["id"]
        result = done.get(tid)
        end = result["stamp"] if result else None
        seconds = (datetime.fromisoformat(end) - datetime.fromisoformat(task["stamp"])).total_seconds() if end else None
        executions.append({"audit_id":task["audit"], "decision_id":task["parent"], "task_id":tid,
            "worker_id":task["worker"], "execution_id":task["data"]["execution_id"],
            "correlation_id":task["data"]["correlation_id"], "asset_id":task["asset"], "start_time":task["stamp"],
            "end_time":end, "elapsed_s":seconds, "status":status[tid], "retry_count":task["data"]["retry_count"],
            "events": events_by_task.get(tid, [])})
    m.update(inventoried=len(subjects), tested=len(tested), endpoints=len(endpoints),
             endpoints_tested=len(endpoints & tested), without_evidence=sorted(set(subjects) - evidence_assets),
             covered_controls=[k for k,v in matrix_view.items() if v["coverage"] == 1],
             pending_controls=[k for k,v in matrix_view.items() if v["missing"]],
             executions=executions, task_states=dict(Counter(status.values())),
             alerts=[e["id"] for e in rows if e["kind"] == "ToolExecution" and
                     e["data"]["status"] in ("timeout","error","unavailable")])
    return m


def evidence_index(rows):
    linked = {}
    for event in rows:
        if event["kind"] in ("Finding", "Validation", "FindingLink"):
            fid = event["id"] if event["kind"] == "Finding" else event["parent"]
            for eid in event["data"]["evidence"]:
                linked.setdefault(eid, set()).add(fid)
    return [{"evidence_id":e["id"], "audit_id":e["audit"], "task_id":e["task"], "worker_id":e["worker"],
             "asset_id":e["asset"], "timestamp":e["stamp"], "related_findings":sorted(linked.get(e["id"], [])),
             **e["data"]} for e in rows if e["kind"] == "Evidence"]
