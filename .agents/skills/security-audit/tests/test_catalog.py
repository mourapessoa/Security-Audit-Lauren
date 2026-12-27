"""Confere a integridade e a execução das listas estendidas. Não mede segurança de um alvo."""
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path

from lab import ASSET, INIT, call, response
from checklist import extended_controls
from workers import specialist, instructions


class ExtendedTests(unittest.TestCase):
    def test_400_distinct_items(self):
        records = list(extended_controls().values())
        self.assertEqual(len(records), 400)
        for key in ("item_id", "title", "reason"):
            self.assertEqual(len(set(r[key] for r in records)), 400, key)
        for row in records:
            self.assertTrue(instructions(specialist(row["base"])))

    def test_no_bulk_skip(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            call(folder, "init", {**INIT, "assets": [{**ASSET, "checks": ["bigtry", "bigtry-down"]}]})
            self.assertEqual(call(folder, "checklist")["total"], 400)
            with self.assertRaises(ValueError):
                call(folder, "finish", {**INIT, "reason":"Exemplo", "accept_gaps":True})

    def test_all_items_dispatched(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            call(folder, "init", {**INIT, "assets": [{**ASSET, "checks": ["bigtry", "bigtry-down"]}],
                                  "limits":{"cycles":400, "token_budget":480000, "per_worker":400}})
            ids = set()
            for _ in range(400):
                task = call(folder, "plan")
                self.assertNotIn(task["item_id"], ids)
                ids.add(task["item_id"])
                call(folder, "submit", response(task, "not-applicable", evidence=[],
                      limitation="Ensaio de transporte da linha " + task["item_id"] + " sem sistema sob avaliação."))
            self.assertEqual(call(folder, "plan")["state"], "closed")
            counts = call(folder, "metrics")["assessment"]
            self.assertEqual(counts["counts"]["NOT_APPLICABLE"], 400)
            self.assertEqual(counts["reviewed"], 0)
