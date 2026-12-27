# Revisão supervisionada de um contrato de API

[Voltar ao README](../README.md) · [Protocolo do Planner](../.agents/skills/security-audit/references/planner-loop.md) · [Triagem com a CLI Go](audit-cli.md)

Use este roteiro para entender como o motor recebe o escopo, distribui uma tarefa, valida a resposta de um revisor e produz os relatórios. Ele usa um contrato fictício de exportação de pedidos. A resposta do revisor faz parte da simulação.

## Executar em um terminal

Use Linux, Bash e Python 3.10+ com SQLite. Execute o bloco inteiro na raiz deste repositório. O exemplo cria uma pasta temporária e usa apenas dados fictícios. O estado fica em `$demo/estado` para consulta.

```bash
demo=$(mktemp -d)
mkdir "$demo/projeto"
engine=(python3 -B -E -s .agents/skills/security-audit/scripts/engine.py)
contexto=(--project "$demo/projeto" --state "$demo/estado" --audit exemplo)

"${engine[@]}" init "${contexto[@]}" <<'JSON'
{
  "authorized": true, "authorization_ref": "demonstracao-ficticia",
  "goal": "Revisar os campos da exportação",
  "architecture": "API fictícia de pedidos",
  "assets": [{
    "key": "pedidos", "kind": "api", "source": "contrato fictício",
    "confidence": "observed", "checks": ["api.fields"]
  }]
}
JSON

tarefa=$("${engine[@]}" plan "${contexto[@]}" </dev/null |
  python3 -c 'import json, sys; print(json.load(sys.stdin)["task"])')
echo "{\"task\": \"$tarefa\", \"worker\": \"api\"}" |
  "${engine[@]}" packet "${contexto[@]}"

"${engine[@]}" submit "${contexto[@]}" <<JSON
{
  "contract": "security-audit/v1", "task": "$tarefa", "worker": "api",
  "result": {
    "outcome": "approved", "confidence": "high",
    "review": {"condition": "Campos previstos", "variations": "Resumo e detalhe", "boundaries": "Somente contrato"},
    "summary": "O contrato fictício declara apenas o total.",
    "limitation": "Implementação fora da amostra.",
    "recommendation": "Manter o teste de contrato.",
    "evidence": [{
      "kind": "metadata", "description": "Campos previstos no exemplo",
      "result": "A lista contém apenas total.", "artifact": "exemplo-pedidos-v1",
      "tool": "manual", "confidence": "high", "validation": "verified"
    }]
  }
}
JSON

"${engine[@]}" plan "${contexto[@]}" </dev/null
"${engine[@]}" metrics "${contexto[@]}" </dev/null
"${engine[@]}" report "${contexto[@]}" --format executive </dev/null
"${engine[@]}" report "${contexto[@]}" --format technical </dev/null
```

## Conferir o resultado

O resultado esperado é uma tarefa concluída, um controle aprovado e zero achados confirmados na amostra. Para ver decisões use `history` com `{"kind":"Decision"}` na entrada padrão. Para avaliar a situação de outro ativo, consulte seu histórico e suas limitações antes de concluir sobre o ambiente.

## Entender os limites

O controle `api.fields` verifica os campos declarados no contrato da amostra. A implementação e as permissões de produção continuam fora do escopo. Para uma revisão real, o Worker precisa de material autorizado e de evidências próprias. A aprovação simulada vale apenas para o exemplo.
