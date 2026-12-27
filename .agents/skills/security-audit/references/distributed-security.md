# Distributed Systems Security Intelligence

O `System Behavior Graph` é uma projeção `behavior` do mesmo diário. Registre a aresta com `observations`, `target`, evidência, `relation` e `provenance` igual a `OBSERVED`, `DOCUMENTED`, `INFERRED` ou `UNVERIFIED`. Use `routes`, `publishes`, `consumes`, `replicates`, `caches`, `authorizes`, `persists`, `crosses`, `confirms` ou `fails-over-to`. Cada relação carrega origem, tarefa e horário. Documentação e inferência não comprovam uma chamada real.

Use `simulate` apenas para uma tarefa habilitada. Forneça `task`, `worker` e `model`. Os modos `security`, `capacity`, `load`, `stress`, `spike`, `soak` e `concurrency` modelam eventos virtuais. Defina `users`, `rate`, `concurrency`, `services`, `regions`, `latency_ms`, `messages`, `duration_s`, `failure_rate`, `queue_limit`. O volume agrupa eventos por segundo, simula fila finita e calcula percentis ponderados. O modelo não mede a latência ou capacidade de um ambiente de cliente.

Exemplo de modelo puramente fictício, com revogação em atraso e confirmação repetida. Compare com os controles ativos usando o mesmo trace em duas simulações.

```json
{"mode":"security","trace_id":"tr-1","transaction_id":"tx-1","faults":["replica-lag","timeout","duplicate"],"controls":{"revocation_check":false,"idempotency":false}}
```

Acompanhe solicitação, autenticação, autorização, validação, processamento, persistência, evento e confirmação. Uma recusa esperada difere de indisponibilidade e de perda de integridade. Compare por instância, política e versão. Registre os casos sem evidência. Veja [execução e escala](scale.md).


## Arquitetura e balanceamento

| Controle | Teste | Procedimento estático ou sintético | Resultado esperado |
| --- | --- | --- | --- |
| `global.regions` | Global Architecture Security | Revisar monólito ou serviços, regiões, zonas, multi-cloud, trânsito e residência. | Cada fronteira tem política de dados e responsável definidos. |
| `global.discovery` | Dependências globais | Revisar DNS, CDN, service discovery, dependências externas e plano de DR. | A recuperação preserva o destino e controles permitidos. |
| `balancing.proxy` | Load Balancing Security | Conferir reverse proxy, TLS, IP encaminhado, headers confiáveis e identidade. | A cadeia de proxies preserva a identidade confiável. |
| `balancing.failover` | Afinidade e failover | Comparar políticas por nó, health checks, sessão sticky e troca de região. | Autenticação, autorização e isolamento persistem durante a troca. |

## Integridade e eventos

| Controle | Teste | Procedimento estático ou sintético | Resultado esperado |
| --- | --- | --- | --- |
| `transaction.idempotency` | Transaction Integrity | Comparar chaves, commits parciais, repetição de cobrança e conciliação. | Cada intenção causa um efeito durável único. |
| `transaction.saga` | Transações distribuídas | Revisar ACID, isolamento, two-phase commit, saga, compensação, inbox e outbox. | Estados parciais têm rollback, compensação ou reconciliação. |
| `concurrency.race` | Concurrency Security | Comparar crédito ou estoque atômico, TOCTOU, lost updates e write skew. | A execução concorrente preserva saldo e reserva. |
| `concurrency.locks` | Bloqueios | Revisar deadlock, ordem de locks, versões, autorização concorrente e expiração. | A validação permanece válida até a escrita. |
| `events.duplicate` | Queue & Event Security | Revisar replay, entregas duplicadas, ordem, retry, consumer e dead-letter queue. | O reprocessamento tem efeito único e não regride versão. |
| `events.policy` | Contratos de evento | Conferir produtores, consumidores, esquema, integridade e mensagens inválidas. | A mensagem respeita contrato e identidade autorizada. |

## Dados, comunicação e resiliência

| Controle | Teste | Procedimento estático ou sintético | Resultado esperado |
| --- | --- | --- | --- |
| `replication.lag` | Distributed Data Security | Comparar primário, réplicas, retenção, backups e consistência eventual. | O uso de réplicas respeita a janela de consistência. |
| `replication.cache` | Cache | Revisar invalidação, origem, contaminação, chave de tenant e revogação. | O cache mantém a separação por usuário, organização e região. |
| `microservices.identity` | Microservices Security | Confrontar mTLS, JWT, expiração, audiência, mesh, identidade e autorização interna. | Cada chamada possui finalidade, audiência e permissão corretas. |
| `microservices.boundary` | Fronteiras internas | Revisar exposição de API interna, distribuição de segredos, gateway e network policy. | A origem do serviço por si só não concede autoridade. |
| `resilience.retry` | Resilience Security | Examinar timeouts, tempestades de retry, circuit breakers, falhas parciais e degradação. | A recuperação preserva integridade sem falha em cascata. |
| `volume.queue` | High-Volume Security | Revisar backpressure, cotas distribuídas e saturação de filas. | Os limites de cada tenant preservam capacidade compartilhada. |
| `volume.resources` | Recursos compartilhados | Avaliar amplificação, pools, contenção, conexões e cache stampede em modelo. | O consumo respeita o orçamento de cada componente. |
| `federation.revocation` | Global Identity & Access | Comparar federação, propagação de privilégios, revogação e tokens entre regiões. | O acesso segue a política vigente em cada região. |
