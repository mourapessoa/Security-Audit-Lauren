"""Medições off-line. Execute diretamente para obter os resultados em JSON."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from lab import ASSET, INIT, call, addr, observed, response
from distributed import simulate
from workload import run_workload


CASES = (
    ("A", 100, "none"), ("B", 1000, "none"), ("C", 10000, "none"),
    ("D", 100, "worker"), ("E", 100, "saturation"), ("F", 100, "database"),
    ("G", 100, "provider"), ("H", 100, "interrupt"), ("I", 100, "shared"),
    ("J", 100, "adapter"),
)


def measure():
    return {case: run_workload({"count": n, "fault": fault, "workers": 4, "queue_limit": 16, "assets": 12})
            for case, n, fault in CASES}


class ScaleTests(unittest.TestCase):
    def test_progressive_capacity(self):
        results = measure()
        for case, n, fault in CASES:
            row = results[case]
            self.assertEqual(row["evidence_count"], n)
            self.assertGreater(row["units_per_second"], 0)
            self.assertLessEqual(row["latency_ms"]["p50"], row["latency_ms"]["p99"])
            if fault in ("worker","provider","database","adapter"):
                self.assertEqual(row["errors"], 1)
                self.assertEqual(row["retries"], 1)
                self.assertEqual(row["proof_sha256"], results["A"]["proof_sha256"])
        self.assertEqual(results["H"]["restarts"], 1)
        self.assertEqual(results["H"]["proof_sha256"], results["A"]["proof_sha256"])
        self.assertEqual(results["I"]["workers"], 1)
        self.assertGreater(results["E"]["throttled_batches"], 0)

    def test_replay_model(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            call(root, "init", {**INIT, "assets":[{**ASSET, "checks":["volume.queue"]}]})
            payload = {**addr(call(root, "plan")), "model":{"mode":"workload","count":25}}
            self.assertEqual(call(root, "simulate", payload), call(root, "simulate", payload))
            sims = call(root, "behavior")["simulations"]
            self.assertEqual(len(sims), 1)
            proof = dict(observed("Medição circunscrita ao lote local."), simulation=sims[0]["id"])
            call(root, "submit", response(payload, "needs-validation", evidence=[proof]))
            self.assertEqual(call(root, "evidence")[0]["proof_sha256"], sims[0]["data"]["proof_sha256"])
            self.assertEqual(call(root, "matrix")["volume.queue"]["coverage"], 0)

    def test_fault_invariants(self):
        for fault in ("replica-lag", "stale-cache", "auth-down", "tenant-switch", "dependency-down"):
            self.assertTrue(simulate({"faults":[fault]})["denied"])
        for fault in ("service-down", "database-down", "queue-down", "consumer-down", "connection-lost"):
            self.assertEqual(simulate({"faults":[fault]})["commits"], 0)
        self.assertTrue(simulate({"faults":["invalid-message"]})["dead_letter"])
        self.assertTrue(simulate({"faults":["region-down"]})["failover"])
        self.assertEqual(simulate({"faults":["duplicate","timeout"]})["commits"], 1)
        faulty = simulate({"faults":["stale-cache"], "controls":{"revocation_check":False}})
        self.assertEqual(faulty["violations"], ["authorization"])
        for mode in ("capacity","stress","soak","spike","load"):
            result = simulate({"mode":mode,"rate":300,"queue_limit":3,"concurrency":1,"regions":1})
            self.assertTrue(result["metrics"]["backpressure"])
            self.assertNotIn("violations", result)
            self.assertEqual(result["metrics"]["offered"],
                             sum(result["metrics"][k] for k in ("rejected","served","backlog")))


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2))
