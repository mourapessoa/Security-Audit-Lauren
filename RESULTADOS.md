# Resultados de laboratório

## Revisão e aprovação na versão 1.2.4

- Em diretórios temporários, `skills@1.12.2` instalou as duas Skills nos perfis pessoais de Claude Code, Codex e Cursor e em um projeto Codex. As quatro cópias corresponderam aos arquivos de origem, executaram o laboratório sintético e chegaram a `VERIFIED`. Na instalação pessoal, a pasta da aplicação permaneceu vazia.
- Os testes `test_review_policy_and_external_actions` e `TestWorkerPolicyIsIndependentOfCaller` verificaram a política de seis restrições entregue aos especialistas. As tentativas simuladas de liberar interação com produção e testes externos foram recusadas pelo `gate` Python.
- O ciclo de tratamento nos dois motores recusou o uso da autorização de leitura ou do pedido de aprovação para iniciar uma correção. O teste Go também recusou a reutilização da aprovação após uma regressão malsucedida.
- Em Linux x86-64, passaram 39 testes Python e 39 testes Go de nível superior. O perfil de cobertura Go registrou 1.401 de 1.401 instruções executadas.
- A validação da instalação verifica arquivos e execução do laboratório. Ela não inclui sessões autenticadas dos clientes, chamadas a modelos ou interação com um ambiente de produção.

## CLI Go na versão 1.2.2

Em Linux x86-64 com Go 1.26.12, os 38 testes Go de nível superior cobriram 1.377 de 1.377 instruções do pacote principal e 1 de 1 em `cmd/lauren`. A contagem bruta do perfil `-covermode=atomic` mede a execução dos testes Go.

- `TestAuditBanner` conferiu o escudo, a versão, a retomada, as cores e a supressão do desenho em saídas de automação.
- O executável rodou em um pseudoterminal com os três arquivos sintéticos do [exemplo da CLI](examples/audit-cli.md). O escudo apareceu na abertura e na retomada, inclusive em modo monocromático. Foi omitido com `--no-banner`, `TERM=dumb`, `stderr` em pipe e `--format json`.
- O relatório JSON continuou idêntico após a retomada, com 10 itens processados, 4 `PASSED`, 6 `NEEDS_REVIEW` e nenhum achado confirmado.

## CLI Go na versão 1.2.1

Em Linux x86-64 com Go 1.26.12, os 37 testes Go de nível superior cobriram 1.360 de 1.360 instruções do pacote principal e 1 de 1 em `cmd/lauren`. O perfil foi conferido por contagem bruta com `-covermode=atomic`. Essa métrica descreve a execução do código Go durante os testes, sem medir a cobertura de segurança de um projeto.

- [Exemplo da CLI](examples/audit-cli.md) com três arquivos Go e de módulo. Foram processados 10 controles, com 4 `PASSED`, 6 `NEEDS_REVIEW` e 7 evidências. Os relatórios antes e depois de `--resume` foram idênticos.
- `TestOneCommand` verificou os oito critérios objetivos em uma árvore sintética com subprojetos. `TestInterruptResumeLocal` retomou após o primeiro item, preservou o histórico final e recusou um inventário alterado.
- `TestProviderBoundaries` e `TestInvalidAdviceKeepsPlan` interceptaram o transporte HTTP. Nenhuma inferência real ou conexão com OpenAI e Ollama foi necessária. A aprovação de controles ficou sob responsabilidade do motor.
- O empacotamento comparou 534 controles, seus Workers e uma rodada supervisionada com Python. Não foram feitos testes externos em aplicações.

## Cobertura Go na versão 1.1.1

A suíte de 27 testes de nível superior foi executada em Linux x86-64 com Go 1.26.12, inclusive a partir do ZIP de fontes. Cada contagem representa as instruções executadas sobre o total instrumentado por `go test`.

| Pacote | v1.1.0 | v1.1.1 |
| --- | ---: | ---: |
| Principal | 804/898 (89,5%) | 900/900 (100%) |
| `cmd/lauren` | 0/1 (0%) | 1/1 (100%) |
| Total | 804/899 (89,4%) | 901/901 (100%) |

Os testes exercitam decisões sobre evidências, revisão de etapas, deduplicação de achados, revalidação, erros de armazenamento, catálogos incompletos e a saída do programa. Uma tarefa iniciada no binário 1.1.0 foi retomada no 1.1.1 com o mesmo identificador. A contagem mudou ao separar a leitura dos catálogos e a criação do laboratório para testar falhas de forma isolada.

Para reproduzir, execute na raiz do projeto ou na raiz do arquivo de fontes extraído.

```sh
go test -count=1 -covermode=atomic -coverprofile=coverage.out ./...
go tool cover -func=coverage.out
```

O [fluxo de validação Go](.github/workflows/validate-go.yml) falha quando há uma instrução sem execução ou um perfil vazio. A métrica mede execução das instruções. Combinações de entradas, caminhos condicionais e cobertura de uma auditoria exigem avaliações próprias.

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

## Etapas incompletas por linguagem

Os [testes de roteamento](.agents/skills/security-audit/tests/test_languages.py) exercitam os 28 critérios de seleção dos quatro perfis e simulam uma etapa incompleta por linguagem. O caso Go encerrou após 5 passagens aprovadas. O caso Rust usou teto de 7, e Kotlin e Java chegaram a 10. Uma pausa após a segunda passagem preservou o ID da tarefa. Uma confirmação antecipada interrompeu o aprofundamento e manteve o tratamento separado.

Em outro cenário, 105 pares de arquivo e tópico sinalizados em dois retornos produziram 100 itens complementares e 5 pendências explícitas. O motor recusou uma referência a outro arquivo, um tópico de linguagem incompatível e limites fora do intervalo. Quando o fim da etapa era desconhecido, a observação permaneceu incerta. As provas foram sintéticas e os testes não compilaram programas dessas linguagens.

## Matriz de cobertura avançada

A comparação abaixo usa como ponto de partida a revisão [169c27d](https://github.com/mourapessoa/Security-Audit-Lauren/commit/169c27d). O catálogo já descrevia os controles. A coluna “Antes” conta comparadores específicos exercitados neste conjunto de categorias. A coluna “Agora” indica quantos passaram pelos cenários sintéticos de divergência, lacuna e referência corrigida. Cada controle é vinculado a uma tarefa do Planner. A coluna de limites indica o que seria preciso verificar separadamente em uma implantação.

| Categoria e ativo | Controle executado | Antes | Agora | Limite da evidência |
| --- | --- | ---: | ---: | --- |
| SSRF em serviço de saída | `injection.ssrf` | 0 | 1 | Contagem de saltos e política declarada |
| HTTP Request Smuggling em proxy e origem | `web.framing` | 0 | 1 | Contagens e decisão declarada de encaminhamento |
| Cache Poisoning e Deception em edge | `web.cache` | 0 | 1 | Particionamento e privacidade declarados |
| Prototype Pollution em objetos | `injection.prototype` | 0 | 1 | Propriedades copiadas e estado do protótipo |
| Desserialização no serviço | `injection.deserialize` | 0 | 1 | Schema aceito e reconstrução de dados |
| Upload em aplicação | `web.upload` | 0 | 1 | Decisões de tamanho, tipo e isolamento |
| Caminhos no armazenamento | `injection.path` | 0 | 1 | Confinamento e vínculos informados |
| GraphQL no resolver | `api.graphql` | 0 | 1 | Campos e orçamento da consulta |
| WebSocket no canal | `api.websocket` | 0 | 1 | Handshake e entrega após revogação |
| OAuth, OIDC e SAML no provedor | `auth.federation` | 0 | 1 | Decisões comuns sobre identidade e sessão |
| Custódia e ciclo de chaves | `secrets.keys` | 0 | 1 | Leitores e uso após retirada |
| IAM e metadados de cloud | `cloud.metadata` | 0 | 1 | Identidade e permissões declaradas |
| Containers e Kubernetes | `infra.container` e `cloud.orchestration` | 0 | 2 | Permissões, identidade e caminhos de rede |
| CI/CD e cadeia de fornecimento | `supply.build` | 0 | 1 | Proveniência e correspondência de digest |
| Ferramentas de agentes | `ai.agency` | 1 | 1 | Decisão sintética de autorização |
| Recuperação de conta | `auth.recovery` | 0 | 1 | Uso único e sessões anteriores |
| Gestão de credenciais | `credentials.lifecycle` | 0 | 1 | Responsável e revogação |
| Consultas SQL | `injection.sql` | 0 | 1 | Contagem de parâmetros e estabilidade declarada |
| Validação de payload | `api.payload` | 0 | 1 | Esquema e propriedades copiadas |
| Failover | `balancing.failover` | 0 | 1 | Comparação do nó primário com a contingência |

Os [20 contratos adicionais](.agents/skills/security-audit/tests/test_contracts.py) usam entradas normalizadas. O ensaio de integração registra 40 execuções de comparação, uma evidência da amostra de referência por controle e zero achados sobre sistemas reais. A [decisão do agente](.agents/skills/security-audit/tests/test_engine.py) já possuía um comparador próprio de permissões, testado com uma permissão excessiva e a recusa corrigida. A [demonstração](.agents/skills/security-audit/tests/demo.py) permite reproduzir o ciclo com as cinco prioridades em uma só auditoria.

O teste de geração de regressões executa o código emitido para upload em processo temporário. O fluxo de geração para os outros 19 contratos usa o mesmo modelo e ainda carece de execução individual da fonte gerada. A cobertura de um projeto depende dos artefatos efetivamente examinados. Consulte `matrix` para as lacunas daquele escopo.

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

## Distribuição 1.0.0

A CLI `skills@1.12.2` em Node.js 22.23.5 listou `security-audit` e `secure-code` a partir do GitHub. A instalação em um projeto temporário com destino Codex preservou os 80 arquivos das duas Skills. O laboratório da cópia instalada devolveu cinco verificações, sete evidências e o tratamento `VERIFIED`. O teste do instalador local repete a cópia com telemetria desativada.

Os quatro [exemplos](docs/capabilities.md) confirmaram a divergência entre tenants, a redução de três confirmações para uma na simulação de entrega duplicada, a recusa de uma decisão indevida de agente e a diferença entre etapa parcial e conclusão desconhecida. O teste de pacote compara os bytes do ZIP e executa a demonstração extraída. São verificações de formato e execução local. A seleção espontânea por outros modelos, a indexação e a aprovação em diretórios dependem de avaliações separadas.
