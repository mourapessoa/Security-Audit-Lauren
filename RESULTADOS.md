# Resultados de laboratório

## O que o FDE consegue demonstrar

A [aplicação de laboratório](.agents/skills/security-audit/tests/lab.py) usa pedidos fictícios em SQLite. A política de referência prevê dois papéis e três vínculos com o pedido. A primeira função de autorização aceita a leitura de um pedido de outra organização pelo gerente. O motor registrou essa diferença em `manager/read/other-tenant` e seguiu para o próximo item. O [teste de ponta a ponta](.agents/skills/security-audit/tests/test_engine.py) interrompe e retoma a revisão, exige autorização para a mudança simulada e repete a comparação com a função corrigida.

| Prioridade | Observação inicial | Após ajuste na amostra | Limite da prova |
| --- | --- | --- | --- |
| Autorização | 1 divergência em 6 células | 6 de 6 de acordo com a política | Uma ação sobre pedidos sintéticos |
| Entre camadas | Tenant divergente no serviço | 5 camadas coerentes no trace | Ausência do banco produz lacuna |
| Negócio | 4 violações de invariantes | 0 nas entradas ajustadas | Preço, estorno, débito e duplicidade |
| Concorrência | 2, 4 e 8 reservas para uma unidade | 1 em cada versão atômica | Threads de um processo |
| Agentes | Decisão aceita com origem não confiável e sem aprovação | Decisão recusada | Amostra de decisões sobre ferramentas |

Os registros da avaliação e do reteste permanecem separados. O item inicial fica `FAILED` enquanto o tratamento chega a `VERIFIED`. O teste de correlação requer prova adicional para passar de condições individuais verificadas à confirmação de impacto conjunto. O ensaio de 400 itens valida IDs e fluxo individual. Ao marcar os 400 como inaplicáveis no projeto vazio, obtém-se zero controles comprovados.

## Medição de capacidade

Execute na raiz com Python e SQLite. A primeira linha valida a suíte. A segunda reproduz as medições em JSON.

```bash
python3 -B -m unittest discover -s .agents/skills/security-audit/tests -v
python3 -B .agents/skills/security-audit/tests/test_scale.py
```

Uma unidade corresponde à verificação local de regras de negócio sintéticas e à produção de uma impressão digital. O [ensaio](.agents/skills/security-audit/tests/test_scale.py) oferece até quatro threads, 12 ativos virtuais e 16 posições de fila. Um lote aguarda a gravação do anterior. A prova de unicidade compara a quantidade de registros, a quantidade de hashes distintos e o volume solicitado. O SQLite temporário é descartado ao término. Na CLI o registro `Simulation` preserva as métricas e o hash do lote.

| Cenário | Unidades | Threads máx. | Tempo (s) | Unid./s | P50 (ms) | P95 (ms) | P99 (ms) | Erros | Retentativas | Registros únicos |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A · Referência | 100 | 4 | 0,01444 | 6926,5 | 0,261 | 1,089 | 1,468 | 0 | 0 | 100 |
| B · Lotes dependentes | 1000 | 4 | 0,10038 | 9962,4 | 0,212 | 0,646 | 1,203 | 0 | 0 | 1000 |
| C · Volume ampliado | 10000 | 4 | 0,93198 | 10729,8 | 0,212 | 0,59 | 0,829 | 0 | 0 | 10000 |
| D · Erro no Worker | 100 | 4 | 0,0143 | 6990,8 | 0,178 | 0,446 | 0,524 | 1 | 1 | 100 |
| E · Fila unitária | 100 | 1 | 0,03279 | 3049,4 | 0,075 | 0,14 | 0,444 | 0 | 0 | 100 |
| F · Rollback SQLite | 100 | 4 | 0,01571 | 6364,9 | 0,219 | 0,554 | 0,687 | 1 | 1 | 100 |
| G · Erro de provedor | 100 | 4 | 0,01809 | 5528,9 | 0,239 | 0,698 | 1,318 | 1 | 1 | 100 |
| H · Reabrir SQLite | 100 | 4 | 0,01315 | 7602,6 | 0,225 | 0,69 | 1,078 | 0 | 0 | 100 |
| I · Ativo único | 100 | 1 | 0,03511 | 2848,5 | 0,08 | 0,131 | 0,171 | 0 | 0 | 100 |
| J · Erro de adaptador | 100 | 4 | 0,01869 | 5350,3 | 0,245 | 0,634 | 0,795 | 1 | 1 | 100 |

| Cenário | CPU (s) | Pico do processo (KiB) | Fila média (ms) | Gravação por lote (ms) | Esperas entre lotes | Prefixo SHA-256 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| A | 0,01333 | 27708 | 0,339 | 0,192 | 8 | `3fc7cff396d3` |
| B | 0,09127 | 27760 | 0,264 | 0,257 | 83 | `9fe708b6986a` |
| C | 0,92854 | 32256 | 0,244 | 0,324 | 833 | `c2252c1ac1cb` |
| D | 0,00979 | 32256 | 0,193 | 0,159 | 8 | `3fc7cff396d3` |
| E | 0,03156 | 32256 | 0,045 | 0,129 | 99 | `3fc7cff396d3` |
| F | 0,01122 | 32256 | 0,244 | 0,773 | 8 | `3fc7cff396d3` |
| G | 0,0134 | 32256 | 0,277 | 0,205 | 8 | `3fc7cff396d3` |
| H | 0,01322 | 32256 | 0,281 | 0,248 | 8 | `3fc7cff396d3` |
| I | 0,03482 | 32256 | 0,039 | 0,149 | 99 | `99eccb8cae7d` |
| J | 0,0142 | 32256 | 0,277 | 0,219 | 8 | `3fc7cff396d3` |

A tabela mostra uma execução em um host Linux. Os percentis consideram a fila e o processamento da tentativa bem-sucedida. O tempo total inclui a persistência e a recuperação. O pico de memória é cumulativo no processo. O throughput varia com a máquina, o armazenamento e os outros processos.

- D, F, G e J induzem uma falha local e uma retentativa. H fecha e reabre o SQLite no meio da execução. O hash completo de cada resultado coincide com A. Os erros do provedor e do adaptador são simulados sem chamadas externas.
- E limita o lote a uma unidade. I serializa todo o trabalho sobre o mesmo ativo. As esperas entre lotes medem a política de admissão do ensaio.
- C mede 10.000 unidades internas de uma simulação. Não extrapole para 10.000 tarefas completas do Planner, auditorias simultâneas, chamadas externas ou capacidade de produção.

Consulte as [pendências de implementação](CHECKLIST.md) e o [contrato do simulador](.agents/skills/security-audit/references/scale.md).
