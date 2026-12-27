"""Regressão de contratos defensivos sobre observações inteiramente fictícias."""
import ast
import hashlib
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from lab import ASSET, INIT, SCRIPTS, addr, call, finding, observed, response
from contracts import CONTRACTS
from controls import verify

# Controle, observação de referência, alteração de uma condição e invariante que deve acusá-la.
CASES = {
    "injection.ssrf": (dict(hops=2, checked_hops=2, outside_policy=False), {"checked_hops": 1}, "egress"),
    "web.framing": (dict(proxy_messages=1, origin_messages=1, ambiguous=False, forwarded=True),
                    {"origin_messages": 0}, "agreement"),
    "web.cache": (dict(personal=True, shared=False, vary_dimensions=2, matched_dimensions=2),
                  {"shared": True}, "privacy"),
    "injection.prototype": (dict(undeclared_copied=0, prototype_preserved=True),
                            {"prototype_preserved": False}, "prototype"),
    "injection.deserialize": (dict(schema_known=True, accepted=True, data_only=True),
                              {"schema_known": False}, "schema"),
    "web.upload": (dict(size=50, limit=100, accepted=True, type_verified=True, executable=False),
                   {"size": 101}, "size"),
    "injection.path": (dict(resolved_inside=True, opened=True, links_checked=True),
                       {"resolved_inside": False}, "confinement"),
    "api.graphql": (dict(cost=10, limit=20, unauthorized_fields=0, accepted=True), {"cost": 21}, "cost"),
    "api.websocket": (dict(origin_valid=True, authenticated=True, connected=True, revoked=True, delivered=False),
                      {"delivered": True}, "channel"),
    "auth.federation": (dict(issuer_valid=True, audience_valid=True, request_bound=True, expired=False, accepted=True),
                        {"audience_valid": False}, "identity"),
    "secrets.keys": (dict(unapproved_readers=0, retired=True, new_use=False), {"new_use": True}, "lifecycle"),
    "cloud.metadata": (dict(approved_identity=False, access=False, excess_grants=0), {"access": True}, "workload"),
    "infra.container": (dict(privileged=False, excess_grants=0), {"privileged": True}, "permissions"),
    "cloud.orchestration": (dict(dedicated_identity=True, unauthorized_paths=0), {"unauthorized_paths": 1}, "network"),
    "supply.build": (dict(attested=True, approved_digest=True, promoted=True), {"approved_digest": False}, "integrity"),
    "auth.recovery": (dict(successful_resets=1, reset_complete=True, old_sessions_valid=False),
                      {"successful_resets": 2}, "one_use"),
    "credentials.lifecycle": (dict(owner_assigned=True, revoked=True, access=False), {"access": True}, "retirement"),
    "injection.sql": (dict(parameters=2, bound_parameters=2, statement_unchanged=True),
                      {"bound_parameters": 1}, "binding"),
    "api.payload": (dict(schema_valid=True, accepted=True, undeclared_copied=0), {"schema_valid": False}, "schema"),
    "balancing.failover": (dict(expected_allowed=False, primary_allowed=False, fallback_allowed=False,
                               tenant_preserved=True), {"fallback_allowed": True}, "policy"),
}


class ContractTests(unittest.TestCase):
    def test_specific_regressions_and_gaps(self):
        self.assertEqual(CASES.keys(), CONTRACTS.keys())
        for check, (valid, delta, rule) in CASES.items():
            with self.subTest(control=check):
                self.assertEqual(verify(check, {**valid, **delta})["violations"], [rule])
                missing = {key: v for key, v in valid.items() if key not in delta}
                self.assertEqual(verify(check, missing)["missing"], list(delta))
                corrected = verify(check, valid)
                self.assertFalse(corrected["violations"] or corrected["missing"])
                with self.assertRaises(ValueError):
                    verify(check, {**valid, "url": "ignored"})
                with self.assertRaises(ValueError):
                    verify(check, {**valid, next(iter(delta)): "true"})

    def test_generated_regression(self):
        check = "web.upload"
        valid, delta, _ = CASES[check]
        with TemporaryDirectory() as directory:
            root = Path(directory)
            call(root, "init", {**INIT, "assets": [{**ASSET, "checks": [check]}]})
            task = call(root, "plan")
            pair = dict(before={**valid, **delta}, after=valid)
            raw = {**addr(task), **pair}
            with self.assertRaises(ValueError):
                call(root, "regression", raw)
            for sample in pair.values():
                call(root, "verify", {**addr(task), "sample": sample})
            code = call(root, "regression", raw)
            self.assertEqual(code, call(root, "regression", raw))
            self.assertEqual(call(root, "metrics")["operations"], 3)
            with self.assertRaises(ValueError):
                call(root, "submit", response(task, evidence=[observed("Somente fonte.", code["execution"])]))
            source = code["source"]
            self.assertEqual(hashlib.sha256(source.encode()).hexdigest(), code["source_sha256"])
            tree = ast.parse(source)
            imports = {n.names[0].name if isinstance(n, ast.Import) else n.module
                       for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))}
            self.assertEqual(imports, {"sys", "contracts", "unittest"})
            program = root / "regression.py"
            program.write_text(source, encoding="utf-8")
            run = subprocess.run([sys.executable, "-B", "-I", "-S", str(program), str(SCRIPTS)],
                                 cwd=root, env={}, timeout=5, capture_output=True, text=True, check=True)
            self.assertIn("Ran 2 tests", run.stderr)
            self.assertFalse(list((root / "project").iterdir()))

    def test_planner_evidence_and_coverage(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            call(root, "init", {**INIT, "assets": [{**ASSET, "checks": list(CASES)}]})
            before = call(root, "matrix")
            for check, (valid, delta, rule) in CASES.items():
                self.assertEqual(before[check]["coverage"], 0)
                task = call(root, "plan")
                self.assertEqual(task["check"], check)
                self.assertIn("verify", task["allowed_tools"])
                bad = call(root, "verify", {**addr(task), "sample": {**valid, **delta}})
                self.assertEqual(bad["violations"], [rule])
                kwargs = {}
                if check in ("supply.build", "credentials.lifecycle"):
                    kwargs = {"sample": "Contrato sintético", "control_state": "TESTED"}
                with self.assertRaises(ValueError):
                    call(root, "submit", response(task, evidence=[observed("Contradição.", bad["execution"])], **kwargs))
                good = call(root, "verify", {**addr(task), "sample": valid})
                proof = observed("Amostra de referência conforme.", good["execution"])
                proof["artifact"] = "tests/test_contracts.py/" + check
                if not kwargs:
                    with self.assertRaises(ValueError):
                        call(root, "submit", response(task, "issue", findings=[finding("Sem prova")], evidence=[proof]))
                call(root, "submit", response(task, evidence=[proof], **kwargs))
            self.assertEqual(call(root, "plan")["state"], "closed")
            after = call(root, "matrix")
            for check in CASES:
                self.assertEqual(after[check]["coverage"], 1)
                self.assertEqual(len(after[check]["evidence"]), 1)
                self.assertEqual(after[check]["confirmed"], [])
            self.assertEqual(call(root, "dashboard")["operations"], 2 * len(CASES))
            self.assertEqual(len(call(root, "evidence")), len(CASES))
