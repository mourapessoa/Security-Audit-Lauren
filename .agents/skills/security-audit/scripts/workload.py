"""Medição offline de unidades sintéticas de uma atribuição. Não cria tarefas do Planner."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import resource
import sqlite3
from tempfile import TemporaryDirectory
import time

from controls import business_rules
from memory import digest, integer, one, require

FAILURES = ("none", "worker", "database", "provider", "adapter", "interrupt", "saturation", "shared")


def resident_kib():
    # Em Linux ru_maxrss pode incluir o pico anterior ao exec do interpretador.
    status = Path("/proc/self/status")
    if status.exists():
        with status.open() as stream:
            for line in stream:
                if line.startswith("VmHWM:"):
                    return int(line.split()[1])
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss


def process(index, asset, issued, deadline, fail):
    start = time.perf_counter()
    if start >= deadline:
        raise TimeoutError("Tempo limite da simulação.")
    if fail:
        raise ConnectionError("Interrupção sintética.")
    values = {"unit_price": 10, "units": 2, "discount": 0, "charged": 20,
              "refund": 0, "balance": 20, "debits": 20, "events": ["effect-" + str(index)]}
    decision = business_rules(values)
    fingerprint = digest([index, asset, values, decision])
    return index, asset, fingerprint, start - issued, time.perf_counter() - start


def run_workload(parameters):
    """Fila limitada. Cada ativo virtual aguarda seu lote anterior antes de prosseguir."""
    fields = {"mode", "count", "assets", "workers", "queue_limit", "fault", "timeout_s", "memory_mb"}
    require(set(parameters) <= fields, "Parâmetros de capacidade inválidos.")
    count = integer(parameters.get("count", 100), 1, 10000)
    assets = integer(parameters.get("assets", 20), 1, 10000)
    limit = integer(parameters.get("queue_limit", 32), 1, 256)
    workers = integer(parameters.get("workers", 4), 1, 8)
    timeout = integer(parameters.get("timeout_s", 30), 1, 60)
    memory = integer(parameters.get("memory_mb", 256), 16, 1024)
    failure = one(parameters.get("fault", "none"), FAILURES)
    width = min(workers, os.cpu_count() or 1, assets, limit)
    batch_size = min(assets, limit)
    if failure == "saturation":
        batch_size = 1
        width = 1
    if failure == "shared":
        assets = width = batch_size = 1
    start, cpu = time.perf_counter(), time.process_time()
    deadline = start + timeout
    errors = retries = restarts = throttles = 0
    writes, waits, elapsed = [], [], []
    in_flight = Counter()
    sentinel = count // 2
    with TemporaryDirectory(prefix="audit-model-") as folder:
        db_path = Path(folder) / "units.sqlite3"
        db = sqlite3.connect(db_path)
        try:
            db.execute("CREATE TABLE checkpoint (unit INTEGER PRIMARY KEY, asset INTEGER, proof TEXT UNIQUE)")
            with ThreadPoolExecutor(max_workers=width) as pool:
                for first in range(0, count, batch_size):
                    if time.perf_counter() >= deadline or resident_kib() > memory * 1024:
                        raise ValueError("Limite de tempo ou memória da simulação atingido.")
                    if count - first > batch_size:
                        throttles += 1
                    pending = {}
                    # Uma única unidade por ativo no lote, com dependência no checkpoint anterior.
                    for index in range(first, min(count, first + batch_size)):
                        fail = index == sentinel and failure in ("worker", "provider", "adapter")
                        asset = index % assets
                        require(asset not in in_flight, "Ativo com escrita simultânea.")
                        in_flight[asset] += 1
                        pending[index] = pool.submit(process, index, asset, time.perf_counter(), deadline, fail)
                    records = []
                    for index, future in pending.items():
                        try:
                            result = future.result(timeout=timeout)
                        except ConnectionError:
                            errors += 1
                            retries += 1
                            time.sleep(0.005)
                            result = pool.submit(process, index, index % assets, time.perf_counter(), deadline, False).result(timeout=timeout)
                        unit, asset, proof, wait, duration = result
                        del in_flight[asset]
                        records.append((unit, asset, proof))
                        waits.append(wait)
                        elapsed.append(duration + wait)
                    before = time.perf_counter()
                    interrupted = first <= sentinel < first + len(records)
                    if interrupted and failure == "database":
                        try:
                            with db:
                                db.execute("INSERT INTO checkpoint VALUES (?,?,?)", records[0])
                                raise sqlite3.OperationalError("Falha sintética antes do commit.")
                        except sqlite3.OperationalError:
                            errors += 1
                            retries += 1
                            time.sleep(0.005)
                    with db:
                        db.executemany("INSERT INTO checkpoint VALUES (?,?,?)", records)
                    if interrupted and failure == "interrupt":
                        db.close()
                        db = sqlite3.connect(db_path)
                        restarts += 1
                        require(db.execute("SELECT COUNT(*) FROM checkpoint").fetchone()[0] == first + len(records),
                                "Checkpoint incompleto.")
                    writes.append(time.perf_counter() - before)
            observed = db.execute("SELECT COUNT(*), COUNT(DISTINCT proof) FROM checkpoint").fetchone()
            require(observed == (count, count), "Evidência ausente ou duplicada.")
            checksum = digest(db.execute("SELECT proof FROM checkpoint ORDER BY unit").fetchall())
        finally:
            db.close()
    seconds = time.perf_counter() - start
    elapsed.sort()
    return {"mode": "workload", "fault": failure, "units": count, "assets": assets, "workers": width,
            "queue_limit": limit, "batch_size": batch_size, "throttled_batches": throttles,
            "seconds": round(seconds, 5), "units_per_second": round(count / seconds, 1),
            "latency_ms": {f"p{q}": round(elapsed[(count * q - 1) // 100] * 1000, 3) for q in (50, 95, 99)},
            "mean_queue_ms": sum(waits) * 1000 / count, "mean_db_batch_ms": sum(writes) * 1000 / len(writes),
            "cpu_s": round(time.process_time() - cpu, 5),
            "peak_process_kib": resident_kib(), "errors": errors,
            "retries": retries, "restarts": restarts, "evidence_count": observed[1], "proof_sha256": checksum}
