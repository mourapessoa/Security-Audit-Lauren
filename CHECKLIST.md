# Plano de verificação e pendências

Cada conclusão vale para o artefato e a amostra indicados. O [teste de aceitação](.agents/skills/security-audit/tests/test_engine.py) usa dados fictícios. Execute `python3 -B -m unittest discover -s .agents/skills/security-audit/tests -v` a partir da raiz.

## Cinco prioridades do FDE

| Verificação | O que deve ser demonstrado | Evidência executável | Limite atual |
| --- | --- | --- | --- |
| Matriz de autorização | Duas funções, três contextos de propriedade e regressão após correção | `test_order_isolation_full_cycle` | Uma ação em SQLite fictício |
| Correlação entre camadas | Detectar troca de tenant e distinguir ausência de amostra | `test_layers` e `test_trace_graph_and_controlled_failure` | Traces fornecidos |
| Regras de negócio | Preservar preço, saldo, devolução e unicidade | `test_business` | Regras de exemplo |
| Corridas | Comparar estoque atômico e leitura desatualizada | `test_race` | Uma máquina e até oito threads |
| Segurança dos agentes | Rejeitar decisão baseada em instrução não confiável e acesso fora da tarefa | `test_agent_permissions` e `test_invalid_budget_and_permissions` | Contratos locais |

## Demonstração

- [x] O laboratório cria três pedidos SQLite e compara seis decisões. A versão inicial da função `Orders.allowed` aplica o papel antes da fronteira do tenant. O caso `manager/read/other-tenant` falhou.
- [x] O motor grava o achado imediatamente, continua a avaliação, recupera uma interrupção e gera o relatório inicial. A segunda fase exige autorização simulada. A fixture corrigida rejeita o acesso indevido e passa nas seis células. O resultado original continua FAILED e o tratamento consta VERIFIED.
- [x] Os testes simulam uma política documental sem restauração demonstrada, correlacionam condições de conta e monitoramento, impedem confirmação sem evidência e exercitam redelivery de evento.
- [x] Os contratos de entrada, retornos, transições, aprovações e recuperação estão em [Planner Loop](.agents/skills/security-audit/references/planner-loop.md).

- [x] Medir [capacidade local e recuperação](RESULTADOS.md) em dez cenários, incluindo 10.000 unidades sintéticas, erro de gravação e interrupção da conexão.
- [x] Conferir o histórico em modo de leitura, a matriz, o painel e o índice de evidências na retomada. Exigir prova própria para confirmar o impacto combinado.

- [x] Validar [20 comparadores adicionais](RESULTADOS.md#matriz-de-cobertura-avançada), gerar e executar uma regressão para o contrato sintético de upload e reproduzir a revisão das cinco prioridades numa execução.
- [x] Recusar o compartilhamento de histórico entre tenants diferentes e exigir nova avaliação do cenário quando uma condição for corrigida ou descartada.

- [x] Validar o [roteamento por linguagem](.agents/skills/security-audit/tests/test_languages.py), obrigações incompletas, retomada e limites do checklist de refinamento.

## Critérios ainda pendentes

- [ ] Validar projetos de exemplo compiláveis de Go, Rust, Kotlin e Java com seus responsáveis, versões e toolchains. O teste atual usa nomes de arquivos autorizados e evidências sintéticas. Avaliar integração com metadados de compilação se for necessária.

- [ ] Validar execução dos demais testes gerados em laboratório e revisão de patches criados para um repositório de demonstração.
- [ ] Ampliar o roteamento por disponibilidade de ferramenta, cotas por ferramenta e desempenho histórico. Medir circuit breakers, expiração de leases, telemetria por Worker e filas de exceção fora da simulação.
- [ ] Validar coleta de inventário assistida em outras stacks, incluindo a equivalência entre versão implantada, configurações e artefatos fornecidos.
- [ ] Medir distribuição entre máquinas com locks renováveis, heartbeat, recuperação de lease, fila persistente e consistência sob particionamento. O SQLite atual atende a um host.
- [ ] Medir CPU, memória, custo real de IA e latência de provedores por implantação. Integrar telemetria e alertas quando houver consumidor autorizado.
- [ ] Validar adaptadores opcionais com versões e bases offline compatíveis. Registrar limitações para cada ferramenta desconectada.
- [ ] Avaliar contratos específicos do cliente para Supabase RLS, GraphQL, WebSocket, SAML, proxy, cache, uploads, controles de build e demais itens do catálogo. Uma linha no guia não é prova de implementação ou de cobertura em produção.
- [ ] Validar criação automática de branch, diff e teste de regressão com revisão e autorização em repositório de laboratório. A versão atual registra autorização e recebe evidência da mudança.
- [ ] Avaliar um ambiente administrado de múltiplos revisores com identidade, chaves e retenção. A versão atual confia no operador e na proteção do arquivo SQLite.

## Distribuição e descoberta

- [x] Manter README em [português](README.md) e [inglês](README.en.md), metadados bilíngues e instruções de instalação.
- [x] Detectar ambas as Skills e instalá-las pela CLI a partir do GitHub. Conferir 80 arquivos e executar a demonstração da cópia instalada.
- [x] Documentar [compatibilidade](docs/compatibility.md) e [quatro exemplos](docs/capabilities.md). Adicionar testes automatizados de distribuição e instalação.
- [x] Preparar [plugin de Skills](docs/distribution.md), validar o manifesto, comparar o arquivo com as fontes e executar a demonstração empacotada.
- [x] Disponibilizar uma consulta manual de visibilidade e métricas públicas em `tools/distribution_status.py`.
- [x] Publicar a tag [v1.0.0](https://github.com/mourapessoa/Security-Audit-Lauren/tree/v1.0.0) e testar a instalação pela tag. Os 80 arquivos instalados correspondem à versão publicada.
- [x] Confirmar as páginas do [projeto](https://skills.sh/mourapessoa/security-audit-lauren) e das duas Skills no Skills.sh. [secure-code](https://skills.sh/mourapessoa/security-audit-lauren/secure-code) · [security-audit](https://skills.sh/mourapessoa/security-audit-lauren/security-audit)
- [ ] Confirmar que as duas Skills aparecem na busca por autor no Skills.sh. A consulta inicial não retornou resultados.
- [ ] Definir a licença com o titular do projeto antes de publicar permissões de reutilização.
- [ ] Conferir a identidade do publicador no portal da OpenAI, enviar o ZIP e acompanhar a revisão para publicação no diretório.
- [ ] Acompanhar dados de instalações e feedback de usuários após a indexação. Não inferir adoção pelo número de testes internos.

## Execução em ambientes exclusivos Go

- [x] Distribuir [binário e fontes](docs/go.md) em arquivos separados da distribuição Python.
- [x] Conferir a política `go-only`, leitura de metadados por autorização, estados, bloqueio, pausa, retomada, entrega idempotente e reteste com dados sintéticos.
- [x] Comparar IDs, textos e roteamento de 534 controles nos dois modos e uma rodada do contrato de revisão.
- [ ] Medir volume sustentável por tamanho do estado JSON e testar outros sistemas e arquiteturas antes de oferecer binários adicionais.
- [ ] Avaliar migração entre estados apenas com autorização, compatibilidade de histórico e testes de restauração.
- [ ] Validar equivalência de hipóteses, cenários, relatórios Markdown e simulações avançadas antes de anunciá-los no modo Go.

## CLI em um comando

- [x] Inventariar a árvore local autorizada com limites, exclusões, tecnologias e sinais de subprojetos. Ver `TestOneCommand`, `TestPolyglotRouting` e `TestDiscoveryLimits`.
- [x] Selecionar controles por indícios e profundidade, registrando o motivo de cada seleção. Encaminhar critérios sem comprovação para revisão.
- [x] Executar o ciclo local, gravar cada resultado, mostrar o painel e recuperar o relatório sem repetir itens. Ver [exemplo](examples/audit-cli.md) e `TestInterruptResumeLocal`.
- [x] Verificar as integrações de priorização da OpenAI e do Ollama com transportes simulados e testar indisponibilidade, limites e respostas inválidas.
- [x] Exercitar as saídas interativa e em linhas para CI com `TestLiveDashboard`.
- [ ] Validar provedores reais com modelos, permissões de envio e orçamento do operador. Medir latência e custo por chamada.
- [ ] Expandir o inventário agregado para limites explícitos entre subprojetos de um monorepo e medir a precisão do roteamento com mais amostras.
- [ ] Adicionar verificações locais somente onde houver critérios reproduzíveis e casos que impeçam aprovação sem prova.

## Revisão de distribuição

- [x] Revalidar no adaptador Python as restrições já aplicadas pelo Planner. Conferir leitura e cópia em diretórios privados, sem seguir links nem sobrescrever arquivos, com `test_snapshot_validates_before_copy` e `test_private_snapshot_boundary`.
- [x] Delimitar o uso de metadados de credenciais, avisos de terceiros e código gerado nas instruções das Skills.
- [ ] Acompanhar a reavaliação externa do catálogo após a publicação. Conferir versão, data e contexto dos [avisos do Socket](https://skills.sh/mourapessoa/security-audit-lauren/security-audit/security/socket) e das avaliações Snyk de [security-audit](https://skills.sh/mourapessoa/security-audit-lauren/security-audit/security/snyk) e [secure-code](https://skills.sh/mourapessoa/security-audit-lauren/secure-code/security/snyk). A aprovação do CI interno não encerra avisos de terceiros.
