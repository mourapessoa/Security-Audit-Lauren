# Evidências e revalidação

A evidência deve permitir localizar e repetir de forma segura a verificação sobre o mesmo artefato. Use dados fictícios, referências relativas e resultados mínimos. A entrada padrão da CLI recebe **apenas resumos já revisados**. Os filtros rejeitam alguns padrões de segredo e dados pessoais. O SQLite não é criptografado pela aplicação. Não envie arquivos brutos, valores de credenciais ou informações pessoais ao mecanismo.

## Evidência e achado no retorno

O exemplo representa o objeto `result` de `submit`. Os índices de evidência começam em zero. O motor persiste identificadores únicos e converte as referências antes de concluir a transação. O evento acrescenta auditoria, tarefa, especialista, ativo, timestamp e hash do registro. `artifact_sha256` é opcional para o hash do artefato já sanitizado.

```json
{
  "outcome": "issue",
  "confidence": "high",
  "summary": "Uma das seis decisões do laboratório divergiu da matriz.",
  "limitation": "Uma única versão da aplicação fictícia.",
  "recommendation": "Exigir vínculo à organização antes do papel.",
  "review": {
    "condition": "Pedidos visíveis ao gerente da mesma organização.",
    "variations": "Dois papéis e três vínculos de propriedade.",
    "boundaries": "A fronteira de organização falhou no exemplo."
  },
  "evidence": [{
    "kind": "control-test", "description": "Matriz da fixture",
    "artifact": "tests/lab.py:Orders.allowed", "tool": "fixture",
    "result": "O gerente recebeu autorização sobre pedido de outro tenant fictício.",
    "confidence": "high", "validation": "verified"
  }],
  "findings": [{
    "title": "Isolamento de pedidos", "location": "tests/lab.py:Orders.allowed",
    "impact": "Exposição potencial de pedidos fora da organização.",
    "fix": "Restringir a consulta ao tenant efetivo.",
    "status": "confirmed", "severity": "HIGH", "classification": "TECHNICAL_VULNERABILITY",
    "evidence": [0]
  }]
}
```

- Tipos aceitos em `kind` são `scanner`, `code`, `config`, `http-request`, `http-response`, `log`, `metadata`, `network`, `cve`, `control-test`, `policy`, `audit-record`, `database`, `screenshot` e `trace`. Para imagem inclua só referência ao artefato revisado.
- Use `execution_reference` para uma execução da própria tarefa ou `simulation` para o ID da simulação correspondente. Para HTTP, informe `http` com `method`, `observed_at` ISO 8601 com fuso e `pair` inteiro. A resposta inclui `status` HTTP. O normalizador retém apenas esses campos. Headers, query, cookies e corpos são descartados.
- Confiança aceita `low`, `medium` ou `high`. Validação da evidência é `observed`, `hypothesis` ou `verified`. Um alerta isolado permanece uma pista. Confirmação exige evidência verificada de confiança média ou alta e revisão do supervisor.
- Estados iniciais de achado são `confirmed`, `suspected`, `hypothesis`, `unvalidated` e `false-positive`. Use `cvss` com `vector`, `score` e `source` se aplicável. Classifique riscos com o [guia de severidade](severity-classification.md).
- Tipos de conclusão são `TECHNICAL_VULNERABILITY`, `ORGANIZATIONAL_CONTROL_GAP`, `GOVERNANCE_GAP`, `OPERATIONAL_RISK`, `COMPLIANCE_GAP`, `THIRD_PARTY_RISK` e `INFORMATIONAL`. Para vincular o mesmo achado a dois testes preserve ativo, título, localização e classe.
- Para uma relação, acrescente `observations` com objetos como `{"target":"fila","relation":"publishes","provenance":"OBSERVED","confidence":"observed","summary":"Vínculo na fixture.","evidence":[0]}`. O destino precisa existir no inventário. Omitir destino registra uma observação do próprio ativo.

## Tratamento individual

1. Após concluir o checklist, obtenha `assessment-report` e chame `plan` na fase `FINDING_REMEDIATION`. O pacote de análise recupera o achado, vínculos e evidências. Use a mesma estrutura de retorno sem `findings`. Acrescente `validation` com `status`, `comparison`, `evidence`, `root_cause`, `impact` e `severity`. Compare esperado, observado, confiabilidade da reprodução e limitações. `confirmed` corresponde a `issue`, `false-positive` a `approved` e `unvalidated` a `needs-validation`.
2. O motor registra `REMEDIATION_PROPOSED`, `FALSE_POSITIVE` ou `VALIDATION_REQUIRED`. O supervisor apresenta causa, proposta de diff, regressão e impacto sistêmico. Cada transição manual usa `treat` com `finding`, `status`, `reason`, `authorized:true` e `authorization_ref`. Registre `APPROVAL_REQUIRED`. Só após decisão explícita do usuário sobre esse achado passe a `REMEDIATING`. Registre uma referência própria da aprovação. Não invente referências nem reutilize a autorização de auditoria, o pedido de aprovação ou uma decisão de correção anterior. A CLI registra a autorização. A implementação ocorre separadamente em ambiente de desenvolvimento autorizado.
3. Documente `FIXED` com `change` (revisão única) e `regression`. Envie `retest` com `finding`, a mesma `change`, `authorized:true` e `authorization_ref`. O Planner cria a tarefa de reteste ao receber `plan`. Compare a evidência anterior e posterior com a mesma regra.
4. No reteste inclua `validation` com `comparison`, `evidence` e `status`. Use `fixed` com `approved`, `partial` ou `still-vulnerable` com `issue` e `unvalidated` com `needs-validation`. Só uma correção comprovada termina em `VERIFIED`. Resultados inconclusivos preservam riscos anteriormente confirmados.
5. Havendo decisão explícita, use `ACCEPTED_RISK` em uma proposta ou `DEFERRED` com motivo. Para revisar o caso novamente, retome a auditoria e solicite `OPEN` após adiamento, aceite ou validação pendente. `plan` fecha a auditoria quando todos os casos estão resolvidos, aceitos ou adiados. O relatório inicial é preservado.
