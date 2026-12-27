"""Modelo determinístico de estados e filas. Sem sockets, carga real, sleeps ou código do alvo."""
from collections import Counter
from math import ceil

from memory import integer, one, require, short

CATEGORIES = ("global", "balancing", "transaction", "concurrency", "events", "replication",
              "microservices", "resilience", "volume", "federation")
KINDS = {
    "distributed": CATEGORIES, "gateway": ("balancing", "microservices"), "balancer": ("balancing",),
    "queue": ("events", "volume"), "consumer": ("events",), "producer": ("events",),
    "replica": ("replication",), "cache": ("replication",), "region": ("global", "federation"),
    "zone": ("global",), "transaction": ("transaction", "concurrency"), "boundary": ("microservices",),
}
RELATIONS = ("routes", "publishes", "consumes", "replicates", "caches", "authorizes", "persists",
             "crosses", "confirms", "fails-over-to")
FAULTS = ("service-down", "latency", "timeout", "replica-lag", "duplicate", "reorder",
          "region-down", "dependency-down", "node-switch", "auth-down", "stale-cache", "race", "tenant-switch",
          "database-down", "connection-lost", "queue-down", "invalid-message", "consumer-down")
CONTROLS = ("idempotency", "version_check", "revocation_check", "tenant_key", "fail_closed", "event_order")
STAGES = ("request", "authentication", "authorization", "validation", "processing", "persistence", "event", "confirmation")


def behavior(rows):
    edges = [e for e in rows if e["kind"] == "AssetRelationship" and e["data"]["relation"] in RELATIONS]
    return {"edges": edges, "simulations": [e for e in rows if e["kind"] == "Simulation"]}


def percentile(histogram, p):
    position = ceil(sum(histogram.values()) * p / 100)
    for latency, weight in sorted(histogram.items()):
        position -= weight
        if position <= 0:
            return latency
    return None


def simulate(raw):
    ranges = {"users": (10, 1_000_000), "rate": (10, 1_000_000), "concurrency": (5, 100_000),
              "services": (2, 1000), "regions": (2, 100), "latency_ms": (25, 60000),
              "messages": (10, 1_000_000_000), "duration_s": (10, 3600), "queue_limit": (100, 1_000_000)}
    require(set(raw) <= set(ranges) | {"faults", "controls", "failure_rate", "transaction_id", "trace_id", "mode"},
            "O modelo só recebe parâmetros sintéticos.")
    config = {k: integer(raw.get(k, default), 1, high) for k, (default, high) in ranges.items()}
    failure = raw.get("failure_rate", 0)
    require(type(failure) in (float, int) and 0 <= failure <= 1, "Fração de falha inválida.")
    faults = {one(f, FAULTS) for f in raw.get("faults", [])}
    controls = dict.fromkeys(CONTROLS, True)
    for key, enabled in raw.get("controls", {}).items():
        require(type(enabled) is bool, "Controle deve ser booleano.")
        controls[one(key, CONTROLS)] = enabled
    mode = one(raw.get("mode", "security"), ("security", "capacity", "stress", "spike", "load", "soak", "concurrency"))
    tx = short(raw.get("transaction_id", "tx-01"))
    trace = short(raw.get("trace_id", "trace-01"))
    # Um ciclo equivale a um segundo virtual. Cada grupo representa requisições de latência igual.
    regions = config["regions"] - int("region-down" in faults)
    duration = config["duration_s"]
    latency = config["latency_ms"] * config["services"] * (3 if "latency" in faults else 1)
    capacity = min(config["users"], config["concurrency"]) * 1000 * regions // latency
    interrupted = bool(faults & {"service-down", "dependency-down", "database-down", "connection-lost", "queue-down", "consumer-down"})
    if interrupted:
        capacity = 0
    if "node-switch" in faults:
        capacity //= 2
    backlog = dropped = processed = errors = peak = requested = 0
    histogram = Counter()
    for tick in range(duration):
        incoming = config["rate"] * (tick + 1 if mode == "stress" else 1)
        if mode == "spike" and tick == duration // 2:
            incoming *= 10
        incoming += config["messages"] // duration + int(tick < config["messages"] % duration)
        requested += incoming
        queued = backlog + incoming
        served = min(queued, capacity)
        dropped += max(0, queued - served - config["queue_limit"])
        backlog = min(queued - served, config["queue_limit"])
        peak = max(peak, backlog)
        if served:
            histogram[latency + (queued - incoming) * 1000 // capacity] += served
        processed += served
        errors = int(processed * failure)
    metrics = {"offered": requested, "served": processed, "rejected": dropped, "errors": errors,
               "throughput": (processed - errors) / duration, "error_rate": (errors + dropped) / requested,
               "backlog": backlog, "backpressure": peak > 0 or dropped > 0, "saturation": peak / config["queue_limit"],
               "latency_ms": {f"p{p}": percentile(histogram, p) for p in (50, 95, 99)}}
    result = {"mode": mode, "config": config, "metrics": metrics, "faults": sorted(faults),
              "controls": controls, "failure_rate": failure, "trace_id": trace, "transaction_id": tx,
              "failover": "region-down" in faults and regions > 0}
    if mode == "concurrency":
        from controls import concurrent_reservation
        result.update(concurrent_reservation({"threads": min(8, max(2, config["concurrency"])), "atomic": controls["version_check"]}))
        return result
    if mode != "security":
        return result

    # Transação fictícia separada da estimativa de capacidade. Contratos esperados são invariantes.
    violations = []
    stale = bool(faults & {"replica-lag", "stale-cache"})
    unavailable = "auth-down" in faults or "dependency-down" in faults
    cross_tenant = "tenant-switch" in faults
    denied = (stale and controls["revocation_check"] or unavailable and controls["fail_closed"]
              or cross_tenant and controls["tenant_key"])
    if not denied:
        if stale or unavailable:
            violations.append("authorization")
        if cross_tenant:
            violations.append("tenant-isolation")
    result["dead_letter"] = "invalid-message" in faults or "consumer-down" in faults
    completed = not denied and not interrupted and not result["dead_letter"] and regions > 0
    retries = int("timeout" in faults)
    attempts = [tx] * (1 + retries + int("duplicate" in faults)) if completed else []
    commits = list(dict.fromkeys(attempts)) if controls["idempotency"] else attempts
    if len(commits) > 1:
        violations.append("duplicate-commit")
    sequence = [2, 1] if "reorder" in faults else [1, 2]
    if completed and "race" in faults:
        # Duas intenções independentes leram a mesma versão do saldo abstrato.
        version = applied = 0
        for observed in (0, 0):
            if controls["version_check"] and observed != version:
                continue
            version = observed + 1
            applied += 1
        if applied > version:
            violations.append("lost-update")
    if completed and not controls["event_order"] and sequence[-1] != max(sequence):
        violations.append("stale-event")
    result.update(violations=violations, retries=retries, commits=len(commits), denied=denied,
                  stages=list(STAGES if completed else STAGES[:3] if denied else STAGES[:5]),
                  result="denied" if denied else "confirmed" if completed else "incomplete")
    return result
