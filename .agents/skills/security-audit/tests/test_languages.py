"""Roteamento, lacunas de conclusão e recuperação do ciclo, sem ler código de cliente."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from lab import ASSET, AUTH, INIT, addr, call, finding, observed, response
from language_review import profiles, route


class LanguageTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def op(self, name, payload=None):
        return call(self.root, name, payload)

    def start(self, files, checks=None):
        self.op("init", {**INIT, "assets": [{**ASSET, "files": files, "checks": checks or ["code.validation"]}]})
        return self.op("plan")

    def gap(self, task, file="handler.go", topic="go.errors", limit=10, status="partial"):
        proof = dict(observed("Saída anterior à confirmação na amostra."), kind="code", artifact=file + ":8")
        step = {"file": file, "topic": topic, "state": status, "observed": proof["result"], "evidence": 0}
        return response(task, "needs-validation", evidence=[proof], completion={"steps": [step], "limit": limit})

    def test_incomplete_lifecycle(self):
        for required, started, finished, expected in (
            (True, True, False, "partial"), (True, False, False, "missing"),
            (True, True, True, "complete"), (True, True, None, "unknown"),
            (False, False, False, "not-applicable"),
        ):
            with self.subTest(expected=expected), TemporaryDirectory() as directory:
                self.root = Path(directory)
                task = self.start(["handler.go"])
                msg = self.gap(task, topic="go.transaction")
                step = msg["result"]["completion"]["steps"][0]
                del step["state"]
                step["progress"] = dict(required=required, started=started, finished=finished)
                self.op("submit", msg)
                row = self.op("history", {"kind": "Completion"})[0]
                self.assertEqual(row["data"]["steps"][0]["state"], expected)
                self.assertEqual(self.op("checklist")["total"], 2 if expected in ("partial", "missing") else 1)
                self.assertIn("go.transaction", self.op("report")["technical"])

    def test_mixed_project(self):
        files = ["a/src/handler.go", "b/src/lib.rs", "c/Flow.kt", "c/Auth.java", "pom.xml",
                 "build.gradle.kts", "Cargo.toml", "go.mod", "example.go.txt"]
        task = self.start(files)
        routed = self.op("packet", addr(task))["language_profiles"]
        self.assertEqual(set(routed), {"go", "rust", "kotlin", "java"})
        self.assertEqual(routed["kotlin"]["files"], ["build.gradle.kts", "c/Flow.kt"])
        self.assertEqual(routed["java"]["files"], ["c/Auth.java"])
        self.assertEqual(route(["pom.xml", "build.gradle", "example.go.txt"]), {})
        for lang, group in routed.items():
            self.assertEqual(len(group["topics"]), 7)
            self.assertTrue(all(k.startswith(lang + ".") for k in group["topics"]))
        self.op("submit", response(task))
        self.assertEqual(self.op("plan")["state"], "closed")
        self.assertEqual(self.op("checklist")["total"], 1)

    def test_no_loop_without_gap(self):
        for state in ("complete", "unknown", "not-applicable"):
            with self.subTest(state=state), TemporaryDirectory() as directory:
                self.root = Path(directory)
                task = self.start(["handler.go"])
                msg = self.gap(task, status=state)
                if state == "complete":
                    msg["result"]["outcome"] = "approved"
                self.op("submit", msg)
                self.assertEqual(self.op("plan")["state"], "closed")
                self.assertFalse(self.op("metrics")["language_reviews"])

    def test_evidence_scope_and_limits(self):
        task = self.start(["handler.go"])
        for msg in (self.gap(task, topic="rust.result"), self.gap(task, file="other.go"),
                    self.gap(task, limit=4), self.gap(task, limit=11), self.gap(task, limit=True)):
            with self.assertRaises(ValueError):
                self.op("submit", msg)
        for field, value in (("validation", "hypothesis"), ("artifact", "other.go"), ("confidence", "low")):
            msg = self.gap(task)
            msg["result"]["evidence"][0][field] = value
            with self.assertRaises(ValueError):
                self.op("submit", msg)
        self.assertEqual(self.op("evidence"), [])

    def test_passes_and_refinement_are_persistent(self):
        cases = (("handler.go", "go.errors", 5), ("lib.rs", "rust.drop", 7),
                 ("Flow.kt", "kotlin.cancellation", 10), ("Task.java", "java.transaction", 10))
        for file, topic, expected in cases:
            with self.subTest(file=file), TemporaryDirectory() as directory:
                self.root = Path(directory)
                t = self.start([file, "extra.go"], ["code.validation", "api.fields"])
                limit = 10 if expected == 5 else expected
                message = self.gap(t, file, topic, limit, "missing")
                self.assertEqual(self.op("submit", message), self.op("submit", message))
                other = self.op("plan")
                self.assertEqual(other["check"], "api.fields")
                self.op("submit", response(other))
                cases_seen = set()
                while len(cases_seen) < 10:
                    child = self.op("plan")
                    self.assertEqual(child["files"], [file])
                    self.assertEqual(child["allowed_tools"], ["manual"])
                    packet = self.op("packet", addr(child))
                    test = packet["test"]
                    review = test["language_review"]
                    self.assertEqual(review["topic"], topic)
                    self.assertEqual(test["origin_test_id"], t["test_id"])
                    self.assertEqual(set(packet["language_profiles"]), {topic.partition(".")[0]})
                    self.assertTrue(any(e["kind"] == "Evidence" for e in packet["context"]))
                    if review["phase"] == "refinement":
                        break
                    self.assertEqual(review["round"], len(cases_seen) + 1)
                    self.assertNotIn(test["title"], cases_seen)
                    cases_seen.add(test["title"])
                    if len(cases_seen) == 2:
                        self.op("pause", {**AUTH, "reason": "Intervalo."})
                        self.op("resume", {**AUTH, "reason": "Continuar."})
                        self.assertEqual(self.op("plan")["awaiting"], child["task"])
                    status = "approved" if expected == 5 else "needs-validation"
                    self.op("submit", response(child, status, evidence=[observed(test["title"])]))
                else:
                    child = self.op("plan")
                    test = self.op("packet", addr(child))["test"]
                self.assertEqual(len(cases_seen), expected)
                self.assertEqual(test["title"], profiles()[topic.partition(".")[0]][topic]["refine"])
                with self.assertRaises(ValueError):
                    self.op("submit", self.gap(child, file, topic))
                self.op("submit", response(child))
                self.assertEqual(self.op("plan")["state"], "closed")
                self.assertEqual(self.op("metrics")["language_reviews"][0]["rounds"], expected)
                self.assertEqual(self.op("checklist")["total"], expected + 3)

    def test_confirmed_stops_and_missing_evidence_unblocks(self):
        for outcome in ("issue", "blocked", "needs-validation"):
            with self.subTest(outcome=outcome), TemporaryDirectory() as directory:
                self.root = Path(directory)
                t = self.start(["handler.go"])
                self.op("submit", self.gap(t))
                child = self.op("plan")
                if outcome == "issue":
                    receipt = self.op("submit", response(child, outcome, findings=[finding("Controle da fixture")]))
                    self.assertEqual(len(receipt["findings"]), 1)
                    task = self.op("plan")
                    self.assertEqual(self.op("packet", addr(task))["test"]["language_review"]["phase"], "refinement")
                    self.op("submit", response(task))
                    self.assertEqual(self.op("plan")["phase"], "FINDING_REMEDIATION")
                else:
                    self.op("submit", response(child, outcome, evidence=[]))
                    self.assertEqual(self.op("plan")["state"], "closed")
                self.assertEqual(self.op("metrics")["language_reviews"][0]["rounds"], 1)

    def test_refinement_cap(self):
        files = [f"module{i}.go" for i in range(15)]
        task = self.start(files, ["code.validation", "code.process"])
        candidates = [(file, topic) for file in files for topic in profiles()["go"]]
        for selected in (candidates[:100], candidates[100:]):
            proofs = [dict(observed("Etapa parcial."), kind="code", artifact=f) for f in files]
            steps = [{"file": f, "topic": topic, "state": "partial",
                      "observed": "Etapa parcial.", "evidence": files.index(f)} for f, topic in selected]
            self.op("submit", response(task, "needs-validation", evidence=proofs, completion={"steps": steps}))
            task = self.op("plan")
        self.op("submit", response(task, "issue", findings=[finding("Primeiro controle")]))
        other = self.op("plan")
        self.op("submit", response(other, "issue", findings=[finding("Segundo controle")]))
        ends = self.op("metrics")["language_reviews"]
        self.assertEqual(sum(e["refinements"] for e in ends), 100)
        self.assertEqual(sum(e["remaining"] for e in ends), 5)
        self.assertIn("5 refinamentos não agendados", self.op("report")["technical"])
