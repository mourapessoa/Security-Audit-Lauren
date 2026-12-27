# Protocolo de execução

Execute os comandos a partir da pasta da skill. O cliente é o supervisor. Cada comando recebe um objeto JSON pela entrada padrão e devolve JSON. Use `</dev/null` quando não houver mensagem. O exemplo abaixo configura um caso fictício. Defina previamente `projeto` e `estado` com os caminhos autorizados pelo operador.

```bash
motor=(python3 -B -E -s scripts/engine.py)
caso=(--project "$projeto" --state "$estado" --audit revisao-1)
"${motor[@]}" init "${caso[@]}" <<'JSON'
{
  "authorized":true, "authorization_ref":"revisao-interna-1",
  "goal":"Revisar autorização de exportação",
  "architecture":"API e fila",
  "limits":{"cycles":12,"parallel":2,"per_worker":6,"token_budget":14400},
  "assets":[{
    "key":"pedidos", "kind":"api", "priority":5,
    "identity":"pedidos-staging", "source":"contrato de entrega",
    "confidence":"observed", "files":["src/export.py"],
    "checks":["api.fields","auth.access"]
  }]
}
JSON
"${motor[@]}" plan "${caso[@]}" </dev/null
```

Use letras minúsculas, números, ponto, hífen e sublinhado nos IDs curtos. Tipos de ativo disponíveis são `domain`, `subdomain`, `ip`, `port`, `service`, `technology`, `version`, `application`, `api`, `endpoint`, `infrastructure`, `dependency`, `cloud` e `device`. A confiança inicial é `observed` ou `hypothesis`. Declare apenas arquivos relativos individuais. Uma lista vazia restringe o especialista ao material fornecido. Cada item em `checks` começa pelo domínio do [checklist](vulnerability-checklist.md).

## Ciclo do supervisor

1. Envie `plan`. O Planner consulta os dois grafos antes de emitir uma tarefa. A chave de deduplicação é ativo, controle e gatilho. A prioridade base varia de 1 a 5 e sobe um ponto para ativos afetados ou relacionados. Subtestes ganham prioridade conforme risco e probabilidade. O tratamento individual ocorre na segunda fase.
2. Se houver `task`, envie `{"task":"ID","worker":"api"}` a `packet`, substituindo os valores pelos retornados. O pacote inclui `review_policy` com os seis limites obrigatórios para todo especialista, além de contrato, auditoria, tarefa, especialista, ativo, instruções, contexto, escopo, meta, controle, restrições, ferramentas, limites e definição de conclusão. Não dê acesso ao arquivo de estado ao Worker.
3. Cada especialista interpreta seus insumos. Se permitido, o supervisor pode executar um adaptador listado em `allowed_tools` e fornecer o resultado ao Worker. Leia [infraestrutura](infrastructure-security.md). Registre o alerta como pista e revise o controle.
4. Confira o retorno abaixo e envie-o a `submit`, com o ID e Worker da atribuição. Um reenvio idêntico durante a auditoria retorna os mesmos IDs. Um resultado conflitante é recusado. Use [evidências e retestes](evidence-management.md) para registrar achados.
5. Consulte `metrics`, depois `plan`. Se o campo `task` vier nulo, consulte o motivo. Aguarde atribuições ativas ou trate o limite atingido. Ao acabar o checklist, `plan` gera `assessment-report`. Com achados, responde com `phase=FINDING_REMEDIATION`. Chame `plan` para tratar cada achado. Sem casos pendentes, a resposta contém `state=closed` e o ID do relatório.

```json
{
  "contract":"security-audit/v1", "task":"ID", "worker":"api",
  "result":{
    "outcome":"needs-validation", "confidence":"medium",
    "summary":"O contrato fornecido descreve os campos internos.",
    "limitation":"Falta a política efetiva de serialização.",
    "recommendation":"Revisar a lista de campos por função.",
    "evidence":[{
      "kind":"metadata", "description":"Contrato sintético",
      "result":"A política de resposta depende de outro componente.",
      "artifact":"contrato-v1", "tool":"manual",
      "confidence":"medium", "validation":"observed"
    }],
    "findings":[], "observations":[]
  }
}
```

## Controle e encerramento

- **Orçamento.** Padrões de 120 atribuições, 60 por Worker, uma simultânea e 144.000 tokens reservados. Cada tarefa consome uma reserva de 1.200. Um ativo recebe uma tarefa por vez. Use `parallel`, `per_agent` e `per_tenant` para limitar trabalhos independentes. Declare pré-requisitos em `depends_on` com chaves de ativos. As gravações são transacionais. Rejeite retornos acima do orçamento do provedor.
- **Pausa.** Para `pause` e `resume` envie `{"authorized":true,"authorization_ref":"decisao-2","reason":"revisar escopo"}`. A pausa vale entre operações. `resume` também permite reabrir uma auditoria encerrada. Consulte `history` para recuperar tarefas sem resultado.
- **Escopo.** `extend` exige autorização, referência e nova lista `assets` no formato de `init`, sem atribuições em andamento. Ativos já conhecidos preservam seu escopo. Separe auditorias quando as permissões mudarem.
- **Aprovação.** O comando `gate` recusa testes externos e interações com produção, inclusive quando a entrada declara aprovação. A operação `review` é local. Para correções, siga [tratamento individual](evidence-management.md#tratamento-individual). Registre a aprovação em `treat` para o achado específico. O motor não executa a correção.
- **Encerramento.** Atribuições iniciadas exigem um resultado. Se faltar material, use `needs-validation` e documente a limitação. Para encerrar com controles pendentes use `finish` com `reason`, `accept_gaps=true`, `authorized=true` e `authorization_ref`. Comunique o caráter parcial da revisão.
- **Saída.** `report --format executive` e `report --format technical` mostram Markdown. Antes do fechamento são prévias. Consulte `metrics` para obter a matriz de cobertura de cada controle. [Consultas relacionais](dual-graph.md)

## Checklist Execution Engine e Deep Security Analysis

O Planner expande o catálogo em registros KitSpec no `init`. Consulte `inventory` e `checklist`. Cada item inclui ID, categoria, ativo, objetivo, procedimento, pré-condições, capacidades, histórico, conclusão e referências. A chave `checks` aceita controles ou categorias. Quando omitida, o tipo de ativo sugere um conjunto inicial que o supervisor deve revisar antes de executar. Inclua `depth` no ativo.

| Resultado de `submit` | Estado do teste | Regra |
| --- | --- | --- |
| `approved` | PASSED | Exige evidência verificada. |
| `issue` | FAILED | Exige achado confirmado com prova. |
| `blocked` | BLOCKED | Indique o pré-requisito ou a autorização ausente. |
| `needs-validation` | NEEDS_REVIEW | Indique o que falta investigar. |
| `not-applicable` | NOT_APPLICABLE | Justifique a exclusão. |

Em conclusões `approved` ou `issue` inclua `review` com resumos técnicos. Em `STANDARD` preencha `condition`. Em `DEEP` (padrão) acrescente `variations` e `boundaries`. Em `EXPERT` acrescente `dependencies` e `combined_impact`. Registre finalidade, entradas, saídas, papéis, fronteiras de confiança e exceções relevantes. Esses campos exigem revisão humana ou do agente supervisor. O motor não julga a qualidade do texto.

O Worker pode propor `hypotheses` no objeto `result` com uma ou mais perguntas fundamentadas. Inclua `description`, `reasoning` (justificativa técnica observável), `risk_level`, `likelihood`, `validation_method`, `confidence` e `potential_impact`. O método é uma descrição para revisão de evidência, nunca um comando. `affected_assets` fica limitado ao ativo e vizinhos autorizados. O Planner deduplica a pergunta normalizada e atribui subteste pelo mesmo controle, sem ampliar autorizações. Consulte `hypotheses`. O ciclo preserva GENERATED, PRIORITIZED, TESTING, CONFIRMED, REJECTED, INCONCLUSIVE ou DEFERRED. Um subteste inconclusivo impede aprovação silenciosa do tópico.

## Operações de supervisão

- `approval_required:true` no ativo exige o comando `approve` com `task`, `worker` e a referência de autorização. `heartbeat` grava sinal do Worker. `cancel` ou `fail` usam tarefa, Worker e `reason`. Um erro de operação deixa o teste bloqueado. `retry` usa a tarefa anterior, autorização e motivo. Há até três atribuições por item interrompido. O Planner distribui a nova tentativa.
- `budget` recebe autorização e `limits` completos para substituir os limites. Se esgotados, avise e aguarde uma decisão. Não reduza a profundidade.
- `verify` recebe tarefa, Worker e `sample`. Consulte [API e negócio](api-security.md), [IA](ai-security.md) ou [sistemas distribuídos](distributed-security.md). Vincule a execução a uma evidência em `submit`. Um sinal isolado não confirma um achado.
- `behavior` lista as relações operacionais e simulações. `scenarios` reúne as correlações. Consulte [cenários](attack-scenarios.md) para os requisitos de comprovação.

## Execução das duas listas

Os IDs `BT-001` a `BT-300` e `BD-001` a `BD-100` são estáveis. A CLI expande `bigtry` e `bigtry-down` na inicialização. Também aceita seleções individuais no formato `auth.bt-001`. Cada linha preserva seu ID de origem, o motivo, o domínio e o contrato de resultado. Consulte `packet` para obter o texto integral do item.

Como referência, para uma rodada de 400 itens em um escopo, reserve ao menos 400 ciclos e 480.000 tokens de planejamento. Proponha ao responsável um orçamento adequado antes da execução. Uma configuração de exemplo é `{"cycles":450,"per_worker":400,"token_budget":540000,"parallel":1}`. Os 50 ciclos adicionais são uma reserva para aprofundamento ou tratamento. Atribuir as duas listas a vários ativos multiplica o número de testes. Redimensione conforme a cobertura e use `budget` com autorização para rever limites. O comando `finish` impede pular coletivamente itens dessas listas.

## Consultas de acompanhamento

As operações abaixo usam os mesmos argumentos `--project`, `--state` e `--audit` da execução. Deixe a entrada vazia para consultar o estado atual.

| Operação | Interpretação |
| --- | --- |
| `matrix` | Uma linha por controle do catálogo. Exibe testes selecionados, executados e sem conclusão, evidências, confirmações atuais, ativos e limitações. `coverage` divide as conclusões com evidência pelo total aplicável selecionado. `null` indica ausência de denominador. `scope` distingue os controles fora da seleção. |
| `dashboard` | Totais por ativo, endpoint e controle, tarefas ativas, reservas, alertas de adaptador, tempos e eventos por execução. A duração inclui o tempo de espera pela resposta do Worker. |
| `evidence` | Índice de evidências por auditoria, tarefa, ativo, Worker e achados, incluindo novos vínculos e retestes. |
| `replay` | Recalcula métricas até o número `seq` de `history` fornecido em `{"through":25}`. Escolha um evento da auditoria após a definição dos testes. Sem número, usa o último evento. Não distribui tarefas nem repete operações. |

Um controle com 100% de conclusão pode conter achados. Use `confirmed` e as limitações junto com o percentual. A contagem de itens não aplicáveis permanece separada na consulta `checklist`.

## Comparadores de contratos e regressões

Para as tarefas compatíveis, consulte [exemplos de entrada](../tests/test_contracts.py) e [campos e invariantes](../scripts/contracts.py). Use `verify` apenas se o Planner o incluiu em `allowed_tools`. Cada `sample` contém booleanos e contagens sintéticas. Compare a divergência com a política do projeto antes de identificar uma deficiência. O campo `missing` aponta lacunas. Uma execução com divergência ou lacuna vinculada impede aprovar o controle.

Quando `regression` for permitido, valide duas amostras fictícias com `verify` na mesma tarefa, uma por chamada. Exemplo para `web.upload`, após receber um pacote do Worker Web.

```json
{"task":"ID","worker":"web","sample":{"size":101,"limit":100,"accepted":true,"type_verified":true,"executable":false}}
```

Repita com `accepted:false` e os mesmos demais valores. Use `regression` com os dois objetos de amostra.

```json
{
  "task":"ID","worker":"web",
  "before":{"size":101,"limit":100,"accepted":true,"type_verified":true,"executable":false},
  "after":{"size":101,"limit":100,"accepted":false,"type_verified":true,"executable":false}
}
```

O retorno contém `source`, `source_sha256` e os IDs das duas verificações. O motor registra a geração e o hash. Ele não grava nem executa o código. Revise a fonte, o hash, os imports e o caminho confiável da própria skill. Antes de executar, exija autorização explícita para a regressão e revisão humana do artefato exato e das dependências. Compare o hash com o arquivo revisado. Restrinja a execução ao laboratório descartável, sem rede nem credenciais, com dados fictícios e limite de tempo. Se algum requisito faltar, mantenha a regressão como proposta pendente. O [teste automatizado](../tests/test_contracts.py) demonstra o processo com limite de cinco segundos, ambiente vazio e diretório temporário. Para a evidência, registre a execução observada separadamente. A regressão valida o comparador em amostras fictícias. Uma correção do aplicativo requer reteste do próprio artefato autorizado.

## Etapas incompletas por linguagem

O roteamento usa os caminhos declarados em `assets[].files`. `packet.language_profiles` contém os arquivos e as obrigações da linguagem identificada. Veja os critérios para [Go e Rust](go-rust.md) e [Kotlin e Java](kotlin-java.md). Projetos mistos preservam as linguagens de cada arquivo. Um `pom.xml` ou `build.gradle` sozinho não escolhe Java ou Kotlin. A seleção pelo nome é uma indicação inicial. Confirme stack, versão, variante e código alcançável na revisão autorizada.

### Quando aprofundar

Antes de encerrar um item, identifique a obrigação, quem a inicia, o critério de sucesso, as saídas antecipadas e quem finaliza ou compensa a operação. Procure a conclusão em callbacks, funções chamadas e limites transacionais autorizados. Compare o comportamento com o requisito. No retorno técnico `result` de `submit` acrescente `completion` ao lado de `evidence`, `summary`, `review`, `limitation` e `recommendation`. Exemplo de fragmento fictício para `files: ["orders.go"]`.

```json
{
  "outcome": "needs-validation",
  "evidence": [{
    "kind": "code", "artifact": "orders.go:48", "tool": "manual",
    "description": "Retorno de erro na fixture",
    "result": "A rotina iniciou a escrita e saiu antes da finalização prevista.",
    "confidence": "medium", "validation": "observed"
  }],
  "completion": {
    "limit": 10,
    "steps": [{
      "file": "orders.go", "topic": "go.transaction", "evidence": 0,
      "observed": "Saída antecipada no caminho de erro. Verificar eventual compensação no chamador.",
      "progress": {"required": true, "started": true, "finished": false}
    }]
  }
}
```

`evidence` na etapa é um índice de base zero do retorno atual. Para um sinal, indique um artefato do mesmo arquivo, opcionalmente com linha, confiança média ou alta e validação observada ou verificada. Identifique a prova concreta de ausência antes de usar `false`. Quando não puder verificar, use `null`. Outra opção é informar `state` sem `progress`.

| Estado | Leitura | Próxima ação |
| --- | --- | --- |
| `complete` | Etapa concluída | Seguir o checklist |
| `partial` | Obrigatória e iniciada, saída incompleta observada | Conferir a evidência |
| `missing` | Obrigatória, omissão observada | Conferir a evidência |
| `unknown` | Falta informação | Pedir artefato ou registrar limitação |
| `not-applicable` | Fora do contrato do caso | Justificar e seguir |

### Regras de execução

1. Use `completion` em uma avaliação técnica. Inclua de 1 a 100 pares únicos de arquivo e tópico. Nunca atribua intenção à pessoa que desenvolveu a funcionalidade. Um sinal pendente exige `needs-validation`. Uma vulnerabilidade já comprovada segue o fluxo imediato de `issue` e Finding. Não combine `completion` com sugestões de hipóteses no mesmo retorno.
2. O ciclo persiste entre chamadas de `plan` e `submit`. O Planner escolhe a próxima pergunta, alternando as etapas sinalizadas. O intervalo configurável é de 5 a 10 passagens por retorno original, com teto padrão de 10. Cinco passagens aprovadas permitem concluir antes do teto. Uma confirmação, bloqueio, inaplicabilidade ou ausência de evidência para prosseguir encerra o ciclo antes disso. Sem fragilidade observada, não há passagens adicionais.
3. Cada passagem recebe somente um arquivo, a prova de origem e o resultado anterior. Siga o objetivo e a etapa de `test.language_review`. Use análise estática manual. Sem recursão, ferramentas de teste ativo ou ampliação do escopo. O Planner oferece os controles principais disponíveis primeiro. Todas as atribuições consomem o orçamento normal. Uma pausa preserva a passagem já atribuída.
4. Depois das passagens com evidência, o Planner monta um checklist complementar `phase=refinement`. Seleciona a pergunta específica de cada etapa sinalizada, elimina repetições por ativo, arquivo e tópico e impõe o teto de 100 refinamentos por auditoria. Os itens principais, as passagens e os 400 itens BigTry têm contagens próprias. Na falta de prova para continuar, documente a limitação em vez de repetir a pergunta.
5. Consulte `history` por `kind=Completion`, `checklist` por `language_review` e `metrics.language_reviews` para motivos de encerramento e itens fora do limite. O relatório técnico preserva a obrigação, a observação e as pendências. Uma passagem aprovada não altera o registro original. Para retomar uma correção comprovada, use o [fluxo de reteste](evidence-management.md).
