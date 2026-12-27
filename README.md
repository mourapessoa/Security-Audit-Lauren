# Skill de segurança para o FDE, Forward Deployed Engineer

A **security-audit** reúne práticas de segurança que um FDE precisa aplicar enquanto desenvolve e integra software no ambiente do cliente. Você descreve a mudança e o que autoriza revisar. A skill organiza o trabalho, associa cada conclusão à evidência que a sustenta e indica o que corrigir ou confirmar antes da entrega.

Imagine uma nova rota de exportação de pedidos. O acesso depende do cliente autenticado, a resposta contém dados pessoais e o arquivo passa por um bucket. Uma única revisão pode acompanhar a autorização na API, os campos exportados, a biblioteca que gera o arquivo, as permissões do bucket e a retenção dos dados. Cada especialista usa o contexto já registrado pelos demais.

## Comece com a prevenção

Use [secure-code](.agents/skills/secure-code/SKILL.md) antes de alterar código sensível em Supabase, Next.js, Node, React, Python, Go e PHP. Abra o repositório no Codex e peça uma revisão delimitada.

```text
$secure-code Revise a mudança de autorização da API de pedidos antes do PR.
Confira papéis, propriedade e isolamento por organização com dados sintéticos.
```

- [Guardrails e exemplos de implementação](.agents/skills/secure-code/references/vectors.md)
- [Como revisar uma mudança com evidências](.agents/skills/secure-code/references/code-review-playbook.md)
- [Modelo de relatório](.agents/skills/secure-code/references/audit-report-template.md)

## Arquitetura do Security Intelligence Engine

O desenho descreve o fluxo previsto para a skill de auditoria. A primeira entrega contém a skill de prevenção e revisão de código. O motor de auditoria, a demonstração e os testes seguem em validação.

```mermaid
flowchart TD
    FDE["FDE · objetivo e escopo"] --> Engine["Intelligence Engine"]
    Engine --> State["State Machine"]
    State -->|Escopo autorizado| Planner["Planner"]
    Graph["Dual Graph"] -->|Contexto e lacunas| Planner
    Planner -->|Tarefa priorizada| Workers["Workers"]
    Workers -->|Entrada e retorno estruturados| Providers["LLM Providers"]
    Providers -->|Análise revisada| Workers
    Workers -->|Operação permitida| Tools["Tool Adapters"]
    Tools -->|Resultado local| Workers
    Workers -->|Resultado estruturado| Evidence["Evidence"]
    Evidence -->|Evidências e validações| Graph
    Graph --> Monitor["Observability"]
    Planner -->|Critérios atendidos| Engine
    Engine --> Monitor
    Monitor --> Reports["Relatórios executivo e técnico"]
```
