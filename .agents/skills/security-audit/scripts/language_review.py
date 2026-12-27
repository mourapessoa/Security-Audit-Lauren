"""Perfis de linguagem e contrato de completude. Não abre arquivos do projeto nem cria tarefas."""
from functools import lru_cache
from pathlib import Path

from memory import integer, note, one, require

SUFFIXES = {".go": "go", ".rs": "rust", ".kt": "kotlin", ".kts": "kotlin", ".java": "java"}
MANIFESTS = {"go.mod": "go", "go.sum": "go", "go.work": "go", "Cargo.toml": "rust", "Cargo.lock": "rust"}
MAX_REFINEMENTS = 100
# Uma pergunta diferente em cada passagem. O Planner pode parar sem repetir a mesma verificação.
PASSES = (
    "Comparar a obrigação com o contrato e a versão aplicável.",
    "Localizar a última etapa efetivamente concluída no caminho normal.",
    "Reconciliar a saída por erro com a limpeza ou compensação exigida.",
    "Conferir se o chamador condiciona a confirmação ao término da etapa.",
    "Procurar um controle compensatório ou uma regressão que contrarie a suspeita.",
    "Comparar o cancelamento ou a interrupção com o estado final documentado.",
    "Verificar a consistência do estado em retomadas e novas tentativas.",
    "Conferir a identidade e as permissões ao atravessar a fronteira do componente.",
    "Reconciliar a evidência com a configuração e a variante de entrega declaradas.",
    "Delimitar o impacto demonstrado, as contraprovas e as lacunas residuais.",
)


@lru_cache(maxsize=1)
def profiles():
    root = Path(__file__).resolve().parents[1] / "references"
    rules = {name: {} for name in set(SUFFIXES.values())}
    for doc in ("go-rust.md", "kotlin-java.md"):
        for line in (root / doc).read_text(encoding="utf-8").splitlines():
            if not line.startswith("| `"):
                continue
            tag, expected, refine = [v.strip() for v in line.strip("|").split("|")]
            topic = tag.strip("`")
            items = rules[topic.partition(".")[0]]
            require(topic not in items and expected and refine, "Critério de linguagem inconsistente.")
            items[topic] = {"expected": expected, "refine": refine}
    return rules


def language(filename):
    path = Path(filename)
    return MANIFESTS.get(path.name, SUFFIXES.get(path.suffix))


def route(files):
    groups = {}
    for filename in files:
        lang = language(filename)
        if lang:
            entry = groups.setdefault(lang, {"files": [], "topics": profiles()[lang]})
            entry["files"].append(filename)
    return groups


STEP_STATES = ("complete", "partial", "missing", "unknown", "not-applicable")


def step_state(step):
    """Um final desconhecido difere de uma saída antecipada tecnicamente observada."""
    if "progress" not in step:
        return one(step["state"], STEP_STATES)
    facts = step["progress"]
    require("state" not in step and isinstance(facts, dict) and
            set(facts) == {"required", "started", "finished"} and
            all(v is None or type(v) is bool for v in facts.values()), "Progresso da etapa inválido.")
    if facts["required"] is False:
        return "not-applicable"
    if None in facts.values():
        return "unknown"
    require(facts["started"] or not facts["finished"], "Conclusão sem início comprovado.")
    if facts["finished"]:
        return "complete"
    return "partial" if facts["started"] else "missing"


def completion(raw, files, evidence, outcome):
    """Um sinal exige obrigação aplicável e observação no mesmo arquivo autorizado."""
    require(isinstance(raw, dict) and set(raw) <= {"steps", "limit"}, "Revisão de etapas inválida.")
    limit = integer(raw.get("limit", 10), 5, 10)
    steps = raw["steps"]
    require(isinstance(steps, list) and 0 < len(steps) <= MAX_REFINEMENTS, "Informe de 1 a 100 etapas.")
    checked, seen = [], set()
    for step in steps:
        file = one(step["file"], files)
        lang = one(language(file), profiles())
        topic = one(step["topic"], profiles()[lang])
        key = (file, topic)
        require(key not in seen, "Etapa repetida no mesmo arquivo.")
        seen.add(key)
        state = step_state(step)
        data = {"file": file, "language": lang, "topic": topic, "state": state, "observed": note(step["observed"]),
                **profiles()[lang][topic]}
        if "progress" in step:
            data["progress"] = step["progress"]
        if state in ("partial", "missing"):
            require(outcome in ("needs-validation", "issue"), "Etapa incompleta exige avaliação explícita.")
            proof = evidence[integer(step["evidence"], 0, len(evidence) - 1)]
            entry = proof["data"]
            require(entry["kind"] in ("code", "config", "control-test", "trace", "audit-record") and
                    entry["validation"] in ("observed", "verified") and entry["confidence"] != "low",
                    "Uma pista sem observação técnica não abre o ciclo.")
            require(entry["artifact"] == file or entry["artifact"].startswith(file + ":"),
                    "Vincule a prova ao arquivo da etapa.")
            data["evidence_id"] = proof["id"]
        elif state == "unknown":
            require(outcome != "approved", "Falta evidência para aprovar a etapa.")
        checked.append(data)
    return {"steps": checked, "limit": limit}
