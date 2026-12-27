"""Invariantes de contratos sintéticos. As entradas são decisões e contagens sem dados brutos."""
from memory import integer, require

# Cada predicado nomeado recebe apenas observações tipadas. Os campos ausentes ficam inconclusivos.
# Nenhuma expressão, URL, amostra de código ou arquivo é interpretado a partir da entrada.
CONTRACTS = {
    "injection.ssrf": {
        "egress": ("hops checked_hops", lambda total, checked: total > 0 and total == checked),
        "destination": ("outside_policy", lambda outside: not outside),
    },
    "web.framing": {
        "agreement": ("proxy_messages origin_messages", lambda proxy, origin: proxy == origin),
        "ambiguity": ("ambiguous forwarded", lambda ambiguous, forwarded: not (ambiguous and forwarded)),
    },
    "web.cache": {
        "privacy": ("personal shared", lambda personal, shared: not personal or not shared),
        "partition": ("vary_dimensions matched_dimensions", lambda vary, matches: matches == vary),
    },
    "injection.prototype": {
        "keys": ("undeclared_copied", lambda extra: extra == 0),
        "prototype": ("prototype_preserved", bool),
    },
    "injection.deserialize": {
        "schema": ("schema_known accepted", lambda known, accepted: known or not accepted),
        "types": ("data_only", bool),
    },
    "web.upload": {
        "size": ("size limit accepted", lambda size, limit, ok: not ok or 0 < size <= limit),
        "content": ("type_verified accepted", lambda verified, ok: not ok or verified),
        "isolation": ("executable", lambda executable: not executable),
    },
    "injection.path": {
        "confinement": ("resolved_inside opened", lambda inside, opened: inside or not opened),
        "links": ("links_checked", bool),
    },
    "api.graphql": {
        "properties": ("unauthorized_fields", lambda n: n == 0),
        "cost": ("cost limit accepted", lambda cost, limit, ok: not ok or cost <= limit),
    },
    "api.websocket": {
        "handshake": ("origin_valid authenticated connected", lambda origin, auth, ok: not ok or (origin and auth)),
        "channel": ("revoked delivered", lambda revoked, delivered: not revoked or not delivered),
    },
    "auth.federation": {
        "identity": ("issuer_valid audience_valid accepted", lambda issuer, aud, ok: not ok or (issuer and aud)),
        "session": ("request_bound expired accepted", lambda bound, expired, ok: not ok or (bound and not expired)),
    },
    "secrets.keys": {
        "custody": ("unapproved_readers", lambda readers: readers == 0),
        "lifecycle": ("retired new_use", lambda retired, used: not retired or not used),
    },
    "cloud.metadata": {
        "workload": ("approved_identity access", lambda approved, access: approved or not access),
        "privileges": ("excess_grants", lambda grants: grants == 0),
    },
    "infra.container": {
        "permissions": ("privileged", lambda privileged: not privileged),
        "capabilities": ("excess_grants", lambda grants: grants == 0),
    },
    "cloud.orchestration": {
        "identity": ("dedicated_identity", bool),
        "network": ("unauthorized_paths", lambda paths: paths == 0),
    },
    "supply.build": {
        "provenance": ("attested promoted", lambda attested, promoted: not promoted or attested),
        "integrity": ("approved_digest promoted", lambda match, promoted: not promoted or match),
    },
    "auth.recovery": {
        "one_use": ("successful_resets", lambda n: n <= 1),
        "revocation": ("reset_complete old_sessions_valid", lambda reset, valid: not reset or not valid),
    },
    "credentials.lifecycle": {
        "ownership": ("owner_assigned", bool),
        "retirement": ("revoked access", lambda revoked, access: not revoked or not access),
    },
    "injection.sql": {
        "binding": ("parameters bound_parameters", lambda n, bound: n > 0 and n == bound),
        "structure": ("statement_unchanged", bool),
    },
    "api.payload": {
        "schema": ("schema_valid accepted", lambda valid, ok: valid or not ok),
        "fields": ("undeclared_copied", lambda n: n == 0),
    },
    "balancing.failover": {
        "policy": ("expected_allowed primary_allowed fallback_allowed", lambda ref, a, b: a == b == ref),
        "identity": ("tenant_preserved", bool),
    },
}
COUNTS = set("hops checked_hops proxy_messages origin_messages vary_dimensions matched_dimensions undeclared_copied "
             "size limit unauthorized_fields cost unapproved_readers excess_grants unauthorized_paths "
             "successful_resets parameters bound_parameters".split())


def check_contract(check, sample):
    rules = CONTRACTS[check]
    fields = {name for names, _ in rules.values() for name in names.split()}
    require(isinstance(sample, dict) and set(sample) <= fields, "Informe somente os campos do contrato.")
    for field, value in sample.items():
        if field in COUNTS:
            integer(value, 0, 10**12)
        else:
            require(type(value) is bool, "Decisão do contrato deve ser booleana.")
    violations = []
    for rule, (names, predicate) in rules.items():
        keys = names.split()
        if sample.keys() >= set(keys) and not predicate(*(sample[name] for name in keys)):
            violations.append(rule)
    return {"method": "contract", "control": check, "violations": violations,
            "missing": sorted(fields - sample.keys())}


def regression_source(check, before, after):
    """Gera somente um teste de contrato. O supervisor revisa antes de executar em diretório isolado."""
    require(check in CONTRACTS, "Sem modelo de regressão para o controle.")
    previous = check_contract(check, before)
    corrected = check_contract(check, after)
    require(previous["violations"] and not previous["missing"], "Informe a divergência inicial sem lacunas.")
    require(not corrected["violations"] and not corrected["missing"], "Informe uma referência corrigida e completa.")
    # Apenas nomes do catálogo, booleanos e inteiros passam pelo contrato. Nunca interpolar texto do revisor.
    sample_a = dict(sorted(before.items()))
    sample_b = dict(sorted(after.items()))
    return f"""# Regressão sintética do controle {check}. Use a pasta scripts da skill revisada.
import sys
import unittest

sys.path.insert(0, sys.argv.pop(1))
from contracts import check_contract


class Regression(unittest.TestCase):
    def test_before(self):
        original = check_contract({check!r}, {sample_a!r})
        self.assertEqual(original["violations"], {previous["violations"]!r})
        self.assertFalse(original["missing"])

    def test_after(self):
        corrected = check_contract({check!r}, {sample_b!r})
        self.assertEqual(corrected["violations"], [])
        self.assertFalse(corrected["missing"])


if __name__ == "__main__":
    unittest.main()
"""
