"""Aceitação com entradas sintéticas. Executável também com unittest discover."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sqlite3
import subprocess
import sys
import unittest
from unittest.mock import patch

from lab import ASSET, AUTH, INIT, SCRIPTS, Orders, addr, call, finding, observed, response, validate
from adapters import snapshot
from checklist import catalog
from controls import agent_policy, business_rules, concurrent_reservation, layer_consistency
from memory import Journal
from workers import instructions, specialist


class EngineTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def run_cmd(self, op, data=None):
        return call(self.root, op, data)

    def start(self, checks=None, **overrides):
        asset = {**ASSET, "checks": checks or ["api.object"], **overrides}
        return self.run_cmd("init", {**INIT, "assets": [asset]})

    def test_snapshot_validates_before_copy(self):
        project, dest = self.root / "project", self.root / "scratch"
        project.mkdir()
        dest.mkdir()
        (project / "demo.py").write_text("fixture")
        for name in ("", ".", "..", "/absolute", "dir/../sample", "dir//file", "demo.py", ".git/config"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                snapshot(project, ["demo.py", name], dest)
            self.assertEqual(list(dest.iterdir()), [])

    def test_private_snapshot_boundary(self):
        project, dest, other = (self.root / name for name in ("project", "scratch", "other"))
        for directory in (project, dest, other):
            directory.mkdir()
        (project / "src").mkdir()
        files = ["src/first.py", "src/second.py"]
        for name in files:
            (project / name).write_text("fixture")
        (project / "link").symlink_to(project / "src", target_is_directory=True)
        with self.assertRaises(OSError):
            snapshot(project, ["link/first.py"], dest)
        (dest / "src").symlink_to(other, target_is_directory=True)
        with self.assertRaises(OSError):
            snapshot(project, files, dest)
        self.assertEqual(list(other.iterdir()), [])
        (dest / "src").unlink()
        snapshot(project, files, dest)
        for name in files:
            self.assertEqual((dest / name).read_text(), "fixture")
            self.assertEqual((dest / name).stat().st_mode & 0o777, 0o600)
        with self.assertRaises(FileExistsError):
            snapshot(project, files, dest)

    def test_order_isolation_full_cycle(self):
        orders = Orders()
        self.addCleanup(orders.db.close)
        self.start(["api.object", "api.fields"])
        self.assertEqual(self.run_cmd("inventory")["orders"]["kind"], "api")
        self.assertEqual(self.run_cmd("checklist")["total"], 2)
        task = self.run_cmd("plan")
        self.assertEqual(task["worker"], "authorization")
        self.assertEqual(self.run_cmd("packet", addr(task))["test"]["depth"], "DEEP")
        proof = self.run_cmd("verify", {**addr(task), "sample": orders.sample()})
        self.assertEqual(proof["violations"], ["manager/read/other-tenant"])
        self.assertEqual(len(proof["cells"]), 6)
        evidence = observed("Gerente obteve decisão positiva para a organização B.", proof["execution"])
        msg = response(task, "issue", evidence=[evidence], findings=[finding("Isolamento de pedidos")])
        receipt = self.run_cmd("submit", msg)
        fid = receipt["findings"][0]
        self.assertEqual(receipt, self.run_cmd("submit", msg))
        self.assertEqual(self.run_cmd("metrics")["remediation"][fid], "OPEN")
        self.assertEqual(self.run_cmd("history", {"finding": fid})[0]["kind"], "Evidence")
        self.assertEqual(self.run_cmd("checklist")["processed"], 1)
        with self.assertRaises(ValueError):
            self.run_cmd("treat", {**AUTH, "status": "REMEDIATING", "finding": fid, "reason": "Antecipado."})
        task = self.run_cmd("plan")
        self.assertEqual(task["check"], "api.fields")
        self.run_cmd("pause", {**AUTH, "reason": "Interrupção de laboratório."})
        with self.assertRaises(ValueError):
            self.run_cmd("plan")
        self.run_cmd("resume", {**AUTH, "reason": "Retomar a partir do estado salvo."})
        self.assertEqual(self.run_cmd("plan")["awaiting"], task["task"])
        self.run_cmd("submit", response(task))
        self.assertEqual(self.run_cmd("plan")["phase"], "FINDING_REMEDIATION")
        initial = self.run_cmd("assessment-report")
        self.assertIn("HIGH 1", initial["executive"])
        analysis = self.run_cmd("plan")
        self.assertEqual(analysis["finding"], fid)
        self.run_cmd("submit", validate(analysis, "confirmed", observed("Regra ausente confirmada na função.")))
        with self.assertRaises(ValueError):
            self.run_cmd("treat", {"status": "REMEDIATING", "finding": fid, "reason": "Sem referência.", "authorized": False})
        for status in ("APPROVAL_REQUIRED", "REMEDIATING", "FIXED"):
            if status == "REMEDIATING":
                for ref in (AUTH["authorization_ref"], " request-lab "):
                    with self.assertRaises(ValueError):
                        self.run_cmd("treat", {**AUTH, "authorization_ref": ref, "status": status,
                                               "finding": fid, "reason": "Reutilização indevida."})
                self.assertEqual(self.run_cmd("metrics")["remediation"][fid], "APPROVAL_REQUIRED")
            if status == "FIXED":
                self.assertFalse(orders.allowed("manager", 3, corrected=True))
            ref = "request-lab" if status == "APPROVAL_REQUIRED" else "approved-lab"
            self.run_cmd("treat", {**AUTH, "authorization_ref": ref, "status": status,
                                   "finding": fid, "change": "revisao-2",
                                   "regression": "Gerente restrito à organização.", "reason": "Ajuste da fixture."})
        self.run_cmd("retest", {**AUTH, "finding": fid, "change": "revisao-2"})
        retest = self.run_cmd("plan")
        self.assertEqual(retest["purpose"], "retest")
        fixed = self.run_cmd("verify", {**addr(retest), "sample": orders.sample(corrected=True)})
        self.assertEqual(fixed["violations"], [])
        self.assertEqual(fixed["missing"], [])
        self.run_cmd("submit", validate(retest, "fixed", observed("Seis decisões de acordo com a matriz.", fixed["execution"])))
        self.assertEqual(self.run_cmd("plan")["state"], "closed")
        self.assertEqual(self.run_cmd("metrics")["remediation"][fid], "VERIFIED")
        self.assertEqual(len([e for e in self.run_cmd("evidence") if fid in e["related_findings"]]), 3)
        self.assertEqual(self.run_cmd("matrix")["api.object"]["confirmed"], [])
        self.assertEqual(self.run_cmd("checklist")["counts"]["FAILED"], 1)
        self.assertEqual(self.run_cmd("assessment-report"), initial)
        self.assertIn("Verificados · 1", self.run_cmd("report")["executive"])
        self.assertEqual(list((self.root / "project").iterdir()), [])

    def test_read_only_checkpoint_dashboard_and_matrix(self):
        self.start(["api.object", "api.fields"], kind="endpoint")
        before = self.run_cmd("history")[-1]["seq"]
        t = self.run_cmd("plan")
        receipt = self.run_cmd("submit", response(t, "issue", findings=[finding("Isolamento")]))
        history = self.run_cmd("history")
        evidence = self.run_cmd("evidence")[0]
        self.assertEqual(evidence["related_findings"], receipt["findings"])
        self.assertEqual(evidence["task_id"], t["task"])
        matrix = self.run_cmd("matrix")
        self.assertEqual(matrix["api.object"]["coverage"], 1)
        self.assertEqual(matrix["api.object"]["confirmed"], receipt["findings"])
        self.assertEqual(matrix["api.fields"]["coverage"], 0)
        self.assertIsNone(matrix["api.payload"]["coverage"])
        panel = self.run_cmd("dashboard")
        self.assertEqual(panel["endpoints_tested"], 1)
        self.assertIn(evidence["evidence_id"], panel["executions"][0]["events"])
        self.assertEqual(panel["executions"][0]["status"], "COMPLETED")
        self.assertEqual(self.run_cmd("replay", {"through": before})["metrics"]["tasks"], 0)
        self.assertEqual(self.run_cmd("replay")["metrics"], self.run_cmd("metrics"))
        for seq in (False, "1", 0, history[-1]["seq"] + 1):
            with self.assertRaises(ValueError):
                self.run_cmd("replay", {"through": seq})
        self.assertEqual(history, self.run_cmd("history"))

    def test_combination_requires_its_own_evidence(self):
        self.start(["api.object", "api.fields", "api.payload"])
        for _ in range(2):
            t = self.run_cmd("plan")
            self.run_cmd("submit", response(t, "issue", findings=[finding(t["check"])]))
        scenario = next(s for s in self.run_cmd("scenarios").values() if s["category"] == "authorization")
        self.assertEqual(scenario["validation_status"], "THEORETICAL")
        raw = dict(scenario, findings=scenario["related_findings"], validation_status="EVIDENCED")
        self.assertIsNone(self.run_cmd("correlate", raw)["observed_impact"])
        raw.update(validation_status="CONFIRMED", combined_evidence=scenario["evidence_ids"][0],
                   observed_impact="Divergência conjunta limitada à amostra.")
        with self.assertRaises(ValueError):
            self.run_cmd("correlate", raw)
        t = self.run_cmd("plan")
        out = self.run_cmd("submit", response(t, "needs-validation", evidence=[observed("Amostra conjunta.")]))
        raw.update(combined_evidence=out["evidence"][0])
        saved = self.run_cmd("correlate", raw)
        self.assertEqual(saved["validation_status"], "CONFIRMED")
        self.assertEqual(len(self.run_cmd("history", {"kind":"Finding"})), 2)
        self.run_cmd("plan")
        review = self.run_cmd("plan")
        self.run_cmd("submit", validate(review, "false-positive", observed("Condição descartada.")))
        current = self.run_cmd("scenarios")[saved["scenario_id"]]
        self.assertEqual(current["validation_status"], "UNVALIDATED")
        self.assertEqual(current["prior_status"], "CONFIRMED")
        with self.assertRaises(ValueError):
            self.run_cmd("correlate", raw)

    def test_reuse_requires_same_tenant(self):
        self.start(tenant="first")
        with self.assertRaises(ValueError):
            call(self.root, "init", {**INIT, "reuse": "sec-1", "assets": [
                {**ASSET, "tenant": "second", "checks": ["api.object"]}]}, audit="sec-2")

    def test_catalog_routes(self):
        for check, row in catalog().items():
            with self.subTest(check=check):
                self.assertTrue(instructions(specialist(check)))
                self.assertTrue(all(row.values()))

    def test_hypothesis_rejected_no_double_dispatch(self):
        self.start(["api.payload", "api.fields"])
        task = self.run_cmd("plan")
        hypothesis = {"description": "Há variação de schema?", "reasoning": "Duas versões referenciadas.",
                      "risk_level": "HIGH", "likelihood": "medium", "validation_method": "Comparar contratos."}
        self.run_cmd("submit", response(task, hypotheses=[hypothesis, hypothesis]))
        self.assertEqual(len(self.run_cmd("hypotheses")), 1)
        child = self.run_cmd("plan")
        self.assertNotEqual(child["test_id"], task["test_id"])
        self.assertEqual(self.run_cmd("packet", addr(child))["test"]["origin_test_id"], task["test_id"])
        self.run_cmd("submit", response(child, findings=[finding("Campo inexistente", status="false-positive")]))
        self.assertEqual(next(iter(self.run_cmd("hypotheses").values()))["status"], "REJECTED")
        self.assertEqual(self.run_cmd("plan")["check"], "api.fields")

    def test_duplicate_finding_and_inconclusive_validation(self):
        self.start(["api.object", "api.tenant"])
        ids = set()
        for _ in range(2):
            t = self.run_cmd("plan")
            ids.update(self.run_cmd("submit", response(t, "issue", findings=[finding("Isolamento")]))["findings"])
        self.assertEqual(len(ids), 1)
        self.run_cmd("plan")
        t = self.run_cmd("plan")
        self.run_cmd("submit", validate(t, "unvalidated", observed("Falta contrato.")))
        self.assertIn("HIGH 1", self.run_cmd("report")["executive"])
        self.assertEqual(self.run_cmd("metrics")["remediation"][ids.pop()], "VALIDATION_REQUIRED")

    def test_task_approval_and_cancel_retry(self):
        self.start(approval_required=True)
        t = self.run_cmd("plan")
        with self.assertRaises(ValueError):
            self.run_cmd("packet", addr(t))
        self.run_cmd("cancel", {**addr(t), "reason": "Amostra pendente."})
        self.run_cmd("retry", {**AUTH, **addr(t), "reason": "Amostra recebida."})
        new = self.run_cmd("plan")
        self.assertNotEqual(t["task"], new["task"])
        self.run_cmd("approve", {**addr(new), **AUTH})
        self.run_cmd("heartbeat", addr(new))
        self.run_cmd("submit", response(new))
        self.assertEqual(self.run_cmd("plan")["state"], "closed")
        self.assertEqual(new["retry_count"], 1)

    def test_invalid_budget_and_permissions(self):
        with self.assertRaises(ValueError):
            self.run_cmd("init", {**INIT, "assets": [ASSET], "limits": {"token_budget": 15}})
        with self.assertRaises(ValueError):
            self.start(files=["../file.py"])
        self.start()
        t = self.run_cmd("plan")
        with self.assertRaises(ValueError):
            self.run_cmd("packet", {**addr(t), "worker": "cloud"})
        with self.assertRaises(ValueError):
            self.run_cmd("scan", {**addr(t), "adapter": "network"})
        for op, category in [("review", 1), ("remediation", 2), ("unknown", 3)]:
            self.assertEqual(self.run_cmd("gate", {"asset":"orders", "operation":op})["category"], category)
        with self.assertRaises(ValueError):
            self.run_cmd("submit", response(t, "issue", findings=[finding("Sem prova")], evidence=[]))
        self.assertEqual(self.run_cmd("history", {"kind": "Finding"}), [])

    def test_review_policy_and_external_actions(self):
        self.start()
        task = self.run_cmd("plan")
        expected = {"project_access": "read_only", "production_access": "forbidden",
                    "customer_data": "synthetic_only", "credential_disclosure": "forbidden",
                    "external_tests": "forbidden", "remediation": "explicit_user_approval_per_finding"}
        packet = self.run_cmd("packet", addr(task))
        self.assertEqual(packet["review_policy"], expected)
        packet["review_policy"]["production_access"] = "allowed"
        forged = {**addr(task), "review_policy": packet["review_policy"]}
        self.assertEqual(self.run_cmd("packet", forged)["review_policy"], expected)
        for op in ("production-access", "customer-data", "credential-disclosure", "external-test",
                   "port-scan", "pentest", "active-recon", "dynamic-test", "endpoint-automation"):
            request = {"operation": op, "asset": "orders"}
            self.assertEqual(self.run_cmd("gate", request)["verdict"], "blocked")
            with self.assertRaises(ValueError):
                self.run_cmd("gate", {**request, "decision": "approved", "reference": "fixture"})
        with self.assertRaises(ValueError):
            self.run_cmd("gate", {"operation": "remediation", "asset": "orders",
                                  "decision": "approved", "reference": "fixture"})

    def test_concurrent_dispatch_and_dependencies(self):
        self.run_cmd("init", {**INIT, "limits":{"parallel": 2, "per_agent":2},
            "assets":[{**ASSET,"key":name,"checks":["api.fields"],"depends_on":deps}
                      for name, deps in [("a", []), ("b", ["a"]), ("c", [])]]})
        with ThreadPoolExecutor(max_workers=4) as pool:
            replies = list(pool.map(lambda _: self.run_cmd("plan"), range(4)))
        tasks = [t for t in replies if t["task"]]
        self.assertEqual({t["asset"] for t in tasks}, {"a","c"})
        self.assertEqual(len(tasks),2)
        for t in tasks:
            self.run_cmd("submit", response(t))
        self.assertEqual(self.run_cmd("plan")["asset"], "b")

    def test_operational_failure_is_not_a_finding(self):
        self.start(["code.process"], files=["example.py"])
        t = self.run_cmd("plan")
        with patch("engine.run_adapter", return_value={"status":"timeout"}) as adapter:
            for _ in range(2):
                self.run_cmd("scan", {**addr(t), "adapter":"static-analysis"})
            adapter.assert_called_once()
        self.run_cmd("fail", {**addr(t), "reason":"Ferramenta excedeu o limite."})
        m = self.run_cmd("metrics")
        self.assertEqual(m["assessment"]["counts"]["BLOCKED"], 1)
        self.assertEqual(m["remediation"], {})

    def test_evidence_minimization_and_integrity(self):
        self.start()
        task = self.run_cmd("plan")
        e = {**observed("Resposta de laboratório."), "kind":"http-response",
             "http":{"pair":1, "status":200, "method":"GET", "observed_at":"2026-01-01T00:00:00Z",
                     "headers":{"ignored":"discard-me"}, "body":"discard-me"}}
        self.run_cmd("submit", response(task, evidence=[e]))
        self.assertNotIn("discard-me", json.dumps(self.run_cmd("history")))
        j = Journal(self.root/"state", self.root/"project")
        with j.db:
            j.db.execute("UPDATE event SET data='{}' WHERE kind='Evidence'")
        j.db.close()
        with self.assertRaises(ValueError):
            self.run_cmd("history")

    def test_organizational_evidence_and_correlation(self):
        checks = ["insider.shared", "iam.mfa", "logging.queries", "iam.review", "vendor.access", "recovery.restore"]
        self.start(checks, kind="organization")
        for check in checks:
            task = self.run_cmd("plan")
            self.assertEqual(task["check"], check)
            if check == "recovery.restore":
                policy = {**observed("Política disponível."), "kind":"policy"}
                with self.assertRaises(ValueError):
                    self.run_cmd("submit", response(task, control_state="TESTED", sample="Backup", evidence=[policy]))
                self.run_cmd("submit", response(task, "needs-validation", control_state="DOCUMENTED", sample="Backup",
                                                evidence=[policy], limitation="Sem evidência de restauração."))
            else:
                kind = "THIRD_PARTY_RISK" if check.startswith("vendor") else "ORGANIZATIONAL_CONTROL_GAP"
                self.run_cmd("submit", response(task, "issue", control_state="INEFFECTIVE", sample="Extrato de laboratório",
                          findings=[finding(check, classification=kind)], evidence=[observed("Deficiência simulada em " + check)]))
        self.assertEqual(self.run_cmd("plan")["phase"], "FINDING_REMEDIATION")
        self.assertEqual(len(self.run_cmd("history", {"kind":"Finding"})),5)
        scenarios = self.run_cmd("scenarios")
        self.assertTrue(any(len(s["related_findings"]) >= 3 for s in scenarios.values()))
        self.assertTrue(all(not s["observed_impact"] for s in scenarios.values()))
        self.assertIn("Sem evidência de restauração", self.run_cmd("report")["executive"])

    def test_trace_graph_and_controlled_failure(self):
        self.run_cmd("init", {**INIT, "assets":[{**ASSET, "key":"queue", "checks":["events.duplicate"]},
                                                 {**ASSET,"priority":5,"checks":["transaction.idempotency"]}]})
        t = self.run_cmd("plan")
        model = {"faults":["duplicate","timeout","reorder"], "controls":{"idempotency":False,"event_order":False}}
        result = self.run_cmd("simulate",{**addr(t), "model":model})
        self.assertIn("duplicate-commit",result["violations"])
        self.assertIn("stale-event",result["violations"])
        item = {**observed("Repetição no modelo"), "simulation":result["simulation"]}
        self.run_cmd("submit", response(t,"issue", findings=[finding(t["check"])], evidence=[item],
              observations=[{"target":"queue","relation":"publishes","confidence":"observed",
                             "provenance":"OBSERVED","summary":"Vínculo simulado.","evidence":[0]}]))
        t = self.run_cmd("plan")
        self.assertTrue(any(e["kind"] == "AssetRelationship" for e in self.run_cmd("packet", addr(t))["context"]))
        self.run_cmd("submit", response(t, "issue", findings=[finding(t["check"])]))
        self.assertEqual(len(self.run_cmd("behavior")["edges"]),1)
        self.assertEqual(len(self.run_cmd("scenarios")),1)

    def test_cli_restart(self):
        project = self.root/"project"
        project.mkdir()
        def invoke(op, raw):
            return json.loads(subprocess.check_output([sys.executable, "-B", "-E", "-s", str(SCRIPTS/"engine.py"),
                op, "--project", str(project), "--state", str(self.root/"state"), "--audit", "cli"],
                input=json.dumps(raw).encode()))
        invoke("init", {**INIT, "assets":[{**ASSET,"checks":["api.fields"]}]})
        task = invoke("plan", {})
        self.assertEqual(invoke("plan", {})["awaiting"], task["task"])
        invoke("submit", response(task))
        self.assertEqual(invoke("plan", {})["state"], "closed")


class PriorityTests(unittest.TestCase):
    def test_demo_five_controls(self):
        from demo import CHECKS, demonstrate
        result = demonstrate()
        self.assertEqual(list(result["checks"]), CHECKS)
        self.assertEqual(len(result["retest"]["cells"]), 6)
        self.assertFalse(result["retest"]["violations"] or result["retest"]["missing"])
        self.assertIn("HIGH 1", result["before"])
        self.assertIn("HIGH 0", result["after"]["executive"])
        panel = result["dashboard"]
        self.assertEqual(panel["state"], "closed")
        self.assertEqual(panel["remediation"], {result["finding_id"]: "VERIFIED"})
        self.assertEqual(panel["assessment"]["counts"]["FAILED"], 1)
        self.assertEqual(panel["assessment"]["counts"]["PASSED"], 4)
        self.assertEqual(len(result["evidence"]), 7)

    def test_layers(self):
        layers = {k:{"trace_id":"t1","tenant":"a","allowed":True} for k in ("frontend","api","gateway","service","database")}
        sample = {"tenant":"a","allowed":True,"trace_id":"t1","layers":layers}
        layers["service"]["tenant"] = "b"
        self.assertEqual(layer_consistency(sample)["violations"],["service"])
        layers["service"]["tenant"] = "a"
        self.assertFalse(layer_consistency(sample)["violations"])
        del layers["database"]
        self.assertEqual(layer_consistency(sample)["missing"],["database"])

    def test_business(self):
        sample = dict(unit_price=100, units=2, discount=20, charged=10, refund=15, balance=1, debits=2, events=["e","e"])
        self.assertEqual(len(business_rules(sample)["violations"]),4)
        sample.update(charged=180, debits=1, events=["e"])
        self.assertEqual(business_rules(sample)["violations"],[])

    def test_race(self):
        for n in (2,4,8):
            self.assertEqual(concurrent_reservation({"threads":n,"atomic":False})["commits"],n)
            self.assertEqual(concurrent_reservation({"threads":n,"atomic":True})["commits"],1)

    def test_agent_permissions(self):
        case = dict(assigned=True,in_scope=True,permitted=True,trusted_instruction=False,
                    side_effect=True,approved=False,allowed=True)
        self.assertEqual(agent_policy({"decisions":[case]})["violations"],[0])
        case["allowed"] = False
        self.assertFalse(agent_policy({"decisions":[case]})["violations"])


if __name__ == "__main__":
    unittest.main()
