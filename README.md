# Lauren Security Intelligence

**Segurança de aplicações (AppSec) para desenvolvedores e para o FDE (Forward Deployed Engineer).**

A Lauren reúne duas **Agent Skills para Claude Code, Codex, Cursor e outros agentes compatíveis** e uma CLI em Go. Use [`secure-code`](.agents/skills/secure-code/SKILL.md) para prevenir falhas ao programar. Na auditoria de segurança, [`security-audit`](.agents/skills/security-audit/SKILL.md) organiza o checklist, correlaciona falhas entre componentes e registra as evidências do reteste.

[English](README.en.md) · [Instalação rápida](#instalação-rápida) · [Cobertura](#o-que-a-lauren-verifica) · [Arquitetura](#como-funciona-o-security-intelligence-engine) · [Resultados](RESULTADOS.md) · [Limites](CHECKLIST.md) · [Baixar CLI](#cli-go-para-windows-e-linux) · [Plugin](#distribuição)

```text
       ▄█▄         LAUREN  //  APPSEC LAB
   ▄▄██▀ ▀██▄▄     ───────────────────────────
 ██▀         ▀██   API      pedidos
 ██   ██      ██   regra    api.object
 ██   ██      ██   matriz   2 perfis × 3 casos
 ▀█▄  ██████ ▄█▀
   ▀█▄     ▄█▀     FAILED   1 acesso indevido
     ▀█▄ ▄█▀       VERIFIED 6/6 corretos
       ▀█▀
```

**Um gerente pode consultar pedidos de outra organização?** No [laboratório de autorização](examples/authorization-matrix/), a regra exige que o gerente e o pedido pertençam à mesma organização. A aplicação fictícia conferia apenas o cargo. A Lauren registrou a divergência, continuou o checklist e repetiu as seis decisões após a correção.

```diff
- "manager/read/other-tenant": true
+ "manager/read/other-tenant": false
```

O [teste de integração](.agents/skills/security-audit/tests/test_engine.py#L66-L123) confirma que a Lauren preserva o resultado inicial `FAILED` e registra a correção como `VERIFIED`. Assim, o FDE consegue mostrar ao cliente o que falhou, o que mudou e qual evidência sustenta a entrega.

Você pode reproduzir a comparação com dados fictícios na raiz do repositório. Use Linux com Python 3.10+ e SQLite.

```bash
python3 -B examples/run.py authorization-matrix
```

## Qual caminho usar

| Objetivo | Ponto de entrada | Resultado |
| --- | --- | --- |
| Implementar ou alterar uma funcionalidade | [`secure-code`](.agents/skills/secure-code/SKILL.md) | Regras de segurança para a stack e casos de teste para acessos permitidos e negados. |
| Revisar um PR, investigar uma lacuna ou retestar uma correção | [`security-audit`](.agents/skills/security-audit/SKILL.md) | Checklist por ativo, evidências, riscos e pendências com histórico. |
| Fazer uma triagem local da árvore autorizada | [`lauren audit .` no terminal](docs/go.md) | Inventário, seleção de controles, painel e relatório em texto ou JSON. |
| Reproduzir cenários e gerar relatórios executivo e técnico | [Motor Python e SQLite](.agents/skills/security-audit/references/planner-loop.md) | Análise supervisionada, correlação entre ativos e reteste individual. |

## Instalação rápida

### Claude Code e projetos em produção

No computador de desenvolvimento, use Git, Node.js 22.20+ e npm para instalar a Skill no perfil do usuário. Confira a origem e eventuais cópias anteriores antes de confirmar. A instalação pessoal funciona em vários projetos e preserva o repositório da aplicação.

```sh
npx skills@1.12.2 add mourapessoa/Security-Audit-Lauren@v1.2.4 --skill security-audit --agent claude-code --global --copy --no-telemetry
```

Abra o Claude Code em uma **cópia local autorizada e sanitizada** da versão implantada. Use o comando da [Skill pessoal](https://code.claude.com/docs/pt/skills) na conversa.

```text
/security-audit Revise o fluxo de exportação deste projeto e apresente as evidências e limitações.
```

A Skill já aplica seis regras. Você pode omiti-las do pedido.

1. Preserve o código e as configurações durante a avaliação inicial.
2. Mantenha o ambiente de produção fora do alcance da revisão.
3. Não acesse dados reais de clientes. Use amostras fictícias.
4. Mantenha credenciais fora de mensagens, arquivos de evidência e relatórios.
5. Restrinja as verificações à análise local e a simulações isoladas. Testes externos são proibidos.
6. Apresente a proposta e aguarde aprovação explícita do usuário para cada correção.

Uma análise da cópia local não comprova a configuração implantada. A Skill orienta o agente, e os motores verificam transições e referências de aprovação. Restrinja também permissões de escrita, rede e integrações no cliente. Consulte a [política de segurança](SECURITY.md).

Para o **Cursor**, troque `--agent claude-code` por `--agent cursor` e peça ao agente que use `security-audit`. No **Codex**, use `--agent codex` e invoque `$security-audit`. Consulte o [guia de instalação](docs/installation.md) para outros clientes.

### Skills para o Codex

Use Git, Node.js 22.20+ e npm. Na pasta em que deseja instalar as Skills, confira a origem e os arquivos que serão copiados. O primeiro comando lista as opções e o segundo instala as duas Skills da [versão v1.2.4](https://github.com/mourapessoa/Security-Audit-Lauren/tree/v1.2.4).

```sh
npx skills@1.12.2 add mourapessoa/Security-Audit-Lauren --list
npx skills@1.12.2 add mourapessoa/Security-Audit-Lauren@v1.2.4 \
  --skill security-audit --skill secure-code \
  --agent codex --project --copy
```

Para instalar sem Node.js, copie a pasta completa de cada Skill para `.agents/skills/`. Neste repositório elas já estão nesse diretório. Veja [instalação manual e outros agentes](docs/installation.md) e [compatibilidade](docs/compatibility.md).

No Codex, escolha o pedido conforme a etapa da entrega. Substitua os caminhos pelos arquivos autorizados.

```text
$secure-code Antes de editar a rota de exportação, revise as permissões
no servidor, os campos de saída e o acesso ao bucket.
```

```text
$security-audit Revise a exportação de pedidos antes do PR.
Autorizo somente a leitura de src/export.py, api/openapi.yaml,
requirements.txt e infra/bucket.tf. Verifique o isolamento por cliente,
os dados exportados, as dependências e as permissões do bucket.
Use dados fictícios. Liste evidências e lacunas nos dois relatórios.
```

Se o plano de infraestrutura omitir a política efetiva do bucket, o revisor registra `NEEDS_REVIEW` e indica qual evidência falta. Uma exportação sanitizada da política pode esclarecer quem tem acesso. A ausência do arquivo, por si só, não comprova exposição pública.

### CLI Go para Windows e Linux

| Sistema | Baixar a versão 1.2.4 | Verificação |
| --- | --- | --- |
| Windows x64 | [**Baixar para Windows**](https://raw.githubusercontent.com/mourapessoa/Security-Audit-Lauren/v1.2.4/dist/lauren-go-1.2.4-windows-amd64.zip) · `lauren.exe` | [SHA-256](https://raw.githubusercontent.com/mourapessoa/Security-Audit-Lauren/v1.2.4/dist/lauren-go-1.2.4-windows-amd64.zip.sha256) |
| Linux x86-64 | [**Baixar para Linux**](https://raw.githubusercontent.com/mourapessoa/Security-Audit-Lauren/v1.2.4/dist/lauren-go-1.2.4-linux-amd64.zip) · `lauren` | [SHA-256](https://raw.githubusercontent.com/mourapessoa/Security-Audit-Lauren/v1.2.4/dist/lauren-go-1.2.4-linux-amd64.zip.sha256) |

Confira o SHA-256 e extraia o ZIP fora do projeto. Cada pacote inclui a Skill e o executável nativo, que funciona sem Python, Node.js ou compilador. A instalação via `npx skills` é separada. Também há [fontes para compilar offline](dist/lauren-go-1.2.4-source.zip).

**Windows** — Abra o PowerShell na pasta extraída. Use `.\lauren.exe version` e `.\lauren.exe demo`. Para executar `lauren audit .` na raiz do projeto, inclua a pasta do executável no `PATH` ou siga o [guia para Windows](docs/go.md#windows-x64).

Experimente primeiro com dados fictícios.

```sh
lauren demo
```

Para a triagem, abra a raiz de um projeto cuja **árvore inteira** você tem autorização para ler.

```sh
lauren audit .
```

Em um terminal interativo, a CLI abre com o [escudo da Lauren](examples/audit-cli.md#escudo-no-terminal), a versão e o modo da auditoria. Use `NO_COLOR=1 lauren audit .` para ver o escudo sem cores ou `lauren audit . --no-banner` para ir direto ao painel. O escudo fica fora do relatório e é omitido com `--format json` ou quando `stderr` está redirecionado.

O comando identifica linguagens e indícios de frameworks, seleciona controles com justificativas e salva cada resultado em `~/.lauren`. Acompanhe o progresso em `stderr` e receba o relatório em `stdout`. Para uma revisão limitada a arquivos específicos, use o [protocolo supervisionado](.agents/skills/security-audit/references/go-only.md). Em projetos exclusivos Go, a política `go-only` restringe os arquivos aceitos.

| Operação | Comando |
| --- | --- |
| Ampliar o roteiro e receber JSON | `lauren audit . --depth expert --format json` |
| Retomar a partir do ID exibido no painel | `lauren audit . --audit ID --resume` |
| Priorizar com Ollama | `lauren audit . --provider ollama --model NOME --allow-ai` |
| Priorizar com OpenAI | `lauren audit . --provider openai --model NOME --allow-ai` |

O padrão é offline. Com autorização explícita, o modelo pode sugerir a ordem de até cinco controles a partir dos IDs selecionados. A OpenAI requer `OPENAI_API_KEY` no ambiente. A CLI preserva o plano local quando a resposta é inválida ou o provedor está indisponível. [Configuração e limites](docs/go.md)

### Como interpretar o painel

**100% indica que o checklist selecionado foi processado.** O catálogo compartilhado tem 534 controles. A CLI automática aplica até oito verificações objetivas de metadados e estrutura, conforme a tecnologia. A presença de um arquivo de teste, por exemplo, só comprova a existência do artefato.

O [exemplo da CLI](examples/audit-cli.md) usa um módulo Go com três arquivos fictícios. Esta é a última linha do painel interativo.

```text
[============] 10/10 OK 4 REV 6 EV 7 FIX 0/0 code.ci
```

| Campo | O que significa neste exemplo |
| --- | --- |
| `10/10` | Dez controles selecionados e processados. |
| `OK 4` · `REV 6` | Quatro aprovações e seis itens `NEEDS_REVIEW`. |
| `EV 7` | Sete evidências de metadados registradas. |
| `FIX 0/0` | Nenhum achado registrado e nenhuma correção verificada. |
| `code.ci` | Último controle processado. |

Use a Skill com a política esperada e as evidências do comportamento observado para avaliar permissões ou regras de negócio.

## O que a Lauren verifica

| Parte da entrega | Controles disponíveis para revisão |
| --- | --- |
| Código e frontend | Autenticação, sessões, injeções, navegador, segredos, consultas e isolamento de dados. |
| APIs e regras de negócio | Permissões por objeto, função e campo, webhooks, pagamentos, limites, idempotência e replay. |
| Cadeia de fornecimento | Lockfiles, dependências transitivas, versões, avisos de segurança e correções disponíveis. |
| Implantação e operação | IAM, cloud, containers, Kubernetes, redes, inventários autorizados, backups e observabilidade. |
| Privacidade e aplicações especializadas | LGPD, mobile, IoT, aplicações com IA, RAG e permissões de agentes. |

O [catálogo de controles](.agents/skills/security-audit/references/vulnerability-checklist.md) orienta a revisão. Para OSINT, rede e pentest, use inventários e relatórios autorizados já disponíveis. O motor não envia tráfego ao alvo. Compare os [exemplos executáveis e seus limites](docs/capabilities.md) com o que precisa comprovar na sua entrega.

### Cinco verificações prioritárias

O motor Python usa `verify` para comparar as amostras fornecidas com as políticas esperadas. Os [testes de aceitação](.agents/skills/security-audit/tests/test_engine.py) exercitam os seguintes casos.

| Controle | Pergunta para o FDE | Evidência do laboratório |
| --- | --- | --- |
| [Authorization Matrix](examples/authorization-matrix/) | Quem pode ler cada pedido? | Seis decisões combinam dois perfis e três relações com o pedido. |
| Cross-layer Analysis | O cliente autenticado continua o mesmo do frontend ao banco? | O teste distingue uma divergência no serviço de uma camada ausente no registro de execução. |
| Business Logic | O valor cobrado respeita o preço, o desconto e o saldo? | O comparador verifica preço, reembolso, saldo e duplicidade de efeitos. |
| Distributed Race Conditions | Duas reservas podem consumir o mesmo estoque? | Em testes locais, duas, quatro e oito threads disputam uma unidade. A versão atômica concede uma reserva. |
| [AI Agent Security](examples/ai-agent-security/) | O agente pode executar uma ação fora das permissões da tarefa? | O teste verifica autorização, origem da instrução e aprovação de efeitos. |

Para reproduzir o ciclo completo com pausa, retomada e reteste, execute na raiz do repositório.

```bash
python3 -B .agents/skills/security-audit/tests/demo.py
```

A demonstração cria pedidos fictícios em um banco temporário. O JSON contém os cinco controles, o relatório inicial, os relatórios finais, o painel e sete evidências. A [matriz de cobertura avançada](RESULTADOS.md#matriz-de-cobertura-avançada) descreve mais 20 contratos executáveis. O supervisor pode [gerar uma proposta de teste de regressão](.agents/skills/security-audit/references/planner-loop.md#comparadores-de-contratos-e-regressões) a partir de duas amostras verificadas.

### Checklists executáveis

- [checklist-bigtry · 300 itens](.agents/skills/security-audit/references/checklist-bigtry.md) reúne controles técnicos, organizacionais e distribuídos, com atenção especial às cinco prioridades.
- [big-checklistTry-down · mais 100 itens](.agents/skills/security-audit/references/big-checklistTry-down.md) cobre lacunas em delegação, cópias restauradas, dados derivados, agentes, transições e retirada de ativos.

Cada item tem ID e uma frase explicando o motivo da verificação. Peça `$security-audit Use bigtry e bigtry-down neste escopo. Registre cada controle individualmente e sinalize as evidências que faltarem.` Defina o escopo e o orçamento antes de iniciar. No `init` supervisionado use `"checks":["bigtry","bigtry-down"]`. As caixas do Markdown são o roteiro. O estado individual fica no SQLite do Python ou no JSON do Go. [Configuração e limites](.agents/skills/security-audit/references/planner-loop.md)

### Revisão por linguagem

Uma operação pode começar bem e retornar sucesso antes da confirmação ou sair por erro sem compensar uma escrita. Peça ao agente que identifique a última etapa comprovada. Inclua os caminhos autorizados para ativar os perfis.

```text
$security-audit Revise somente api/orders.go e jobs/Sync.kt.
Confira a finalização das transações e a saída por cancelamento.
Aprofunde apenas etapas com sinal técnico. Registre lacunas e siga para
os outros itens. Use só leitura e apresente o checklist complementar.
```

| Arquivos | Exemplos de pontos que o agente confere |
| --- | --- |
| [Go](.agents/skills/security-audit/references/go-rust.md#go) | Erros, contexto, `Commit`, rollback e encerramento de goroutines |
| [Rust](.agents/skills/security-audit/references/go-rust.md#rust) | Result, Drop, cancelamento de futuros, blocos unsafe e features |
| [Kotlin](.agents/skills/security-audit/references/kotlin-java.md#kotlin) | Nulabilidade, coroutines, Flow e transações com suspensão |
| [Java](.agents/skills/security-audit/references/kotlin-java.md#java) | Fechamento de recursos, exceções, tarefas assíncronas, contexto de identidade e JDBC |
| [Python e PHP](.agents/skills/security-audit/references/web-languages.md) | Fechamento de recursos, exceções, transações e encerramento da resposta |
| [JavaScript e TypeScript](.agents/skills/security-audit/references/web-languages.md) | Promessas, contratos de saída, validação de dados em execução e tratamento de erros |

O [perfil de cada linguagem](.agents/skills/security-audit/references/runtime.json) seleciona os critérios pelos arquivos autorizados. Quando a evidência indica uma etapa obrigatória parcial ou ausente, o Planner prevê **5 a 10 passagens** distintas. Pode encerrar mais cedo ao confirmar um achado, encontrar um bloqueio ou esgotar as evidências. Uma anotação TODO, sozinha, é uma pista.

O Planner mantém o restante do checklist em andamento e limita o refinamento a **100 itens adicionais por auditoria**. Consulte o [protocolo por linguagem](.agents/skills/security-audit/references/planner-loop.md#etapas-incompletas-por-linguagem) e o [exemplo de uma etapa incompleta](examples/incomplete-implementations/).

### Unified Security Intelligence

- **Technical Security Assessment** analisa código, contratos de API e configurações da mudança. [Controles técnicos](.agents/skills/security-audit/references/vulnerability-checklist.md)
- **Organizational Security Assessment** cobre 15 categorias, de gestão de identidades à continuidade do negócio. A revisão distingue uma política documentada de um controle em operação. Use identificadores de funções sem dados pessoais. [Organizational Security Intelligence](.agents/skills/security-audit/references/organizational-security.md)
- **Attack Scenario Intelligence** relaciona achados de autorização, back-office, contas, integrações, privacidade, detecção e sistemas distribuídos. Regras de coocorrência produzem cenários teóricos. A revisão de um cenário sustentado exige vínculos observados. A confirmação do efeito conjunto exige prova independente. Os achados são contados uma vez. [Regras de correlação](.agents/skills/security-audit/references/attack-scenarios.md)
- **Distributed Systems Security Intelligence** modela filas, timeouts, concorrência e falhas parciais com dados sintéticos. O System Behavior Graph projeta relações e traces documentados no mesmo diário. A simulação de escala agrupa operações por segundo virtual. [Exemplo com mensagens duplicadas](examples/distributed-systems/), [contratos distribuídos](.agents/skills/security-audit/references/distributed-security.md) e [limites de escala](.agents/skills/security-audit/references/scale.md)

## Como acompanhar uma avaliação

| Durante a entrega | O que conferir |
| --- | --- |
| Planejamento | Objetivo, lista de ativos, arquivos permitidos, controles, prioridades e lacunas. |
| Revisão técnica | Por que cada tarefa existe, quem a recebeu, quais evidências foram observadas e quais conclusões ainda dependem de confirmação. |
| Relatório executivo | Quantos riscos permanecem abertos, quais são os ativos afetados, cobertura e distribuição por severidade. |
| Relatório técnico | Localização, impacto, evidência, ferramenta, recomendação, histórico e resultado dos retestes. |

### Duas fases com progresso independente

O **Checklist Execution Engine** transforma os controles em itens executáveis inspirados no formato KitSpec. O Planner escolhe uma tarefa por vez ou atribui tarefas independentes até o limite configurado. Durante a avaliação, um achado é gravado com suas evidências e o checklist continua. `assessment-report` preserva o relatório da fase A. Erros operacionais não viram achados.

Na fase B, `FINDING_REMEDIATION`, cada achado passa por análise, proposta, decisão do operador e reteste. A tentativa inconclusiva preserva o último risco confirmado. Uma correção verificada mantém o registro histórico do teste que falhou. Veja [protocolo da CLI](.agents/skills/security-audit/references/planner-loop.md) e [reteste](.agents/skills/security-audit/references/evidence-management.md).

O **Deep Security Analysis Engine** registra a condição principal em `STANDARD`, acrescenta variações e limites em `DEEP`, o padrão, e pede relações e impacto conjunto em `EXPERT`. O especialista propõe hipóteses com origem e evidência. O Planner prioriza subtestes e evita repetições. A avaliação do conteúdo é supervisionada pelo FDE.

No Go, `audit` mostra o progresso e `report` recupera o resultado. No Python, consulte `matrix` para cobertura, `dashboard` para execuções e alertas, `evidence` para as provas e `replay` para um ponto do histórico. Para retomar, use o mesmo motor, versão, projeto, pasta privada e ID. Separe o estado por cliente e ambiente. [Comandos de acompanhamento](.agents/skills/security-audit/references/planner-loop.md#consultas-de-acompanhamento)

## Como funciona o Security Intelligence Engine

A Skill orienta o agente na interpretação do pedido. O motor mantém o estado, aplica limites e produz relatórios. O planejamento central e os dois grafos têm como referência conceitual o [ARTEX](https://github.com/pnw-labs/ARTEX_public).

```text
Planner -> Workers -> Evidence -> Dual Graph -> Planner
```

### Os quatro pilares

1. O **Planner** consulta o escopo, as decisões e os controles pendentes. Só ele cria tarefas. A cada retorno, decide entre priorizar outro controle, verificar uma suspeita, aguardar ou encerrar.
2. Os **Workers** recebem uma atribuição delimitada e os resultados relevantes. O especialista em APIs, por exemplo, pode registrar que o serviço de exportação depende do bucket já autorizado.
3. **Evidence** exige referências técnicas para os achados, distingue hipóteses de fatos verificados e relaciona os retestes à descoberta original.
4. O **Dual Graph** associa ativos e relações no Asset Graph a tarefas, evidências e decisões no Exploration Graph. Na próxima rodada, o Planner reavalia a prioridade dos ativos relacionados.

<details>
<summary>Ver diagrama de execução e pontos de aprovação</summary>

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
    State --> Assessment["Avaliação · checklist"]
    Assessment -->|Relatório inicial| Remediation["Tratamento individual e reteste"]
    Remediation --> Planner
    Engine --> Monitor
    Monitor --> Reports["Relatórios executivo e técnico"]
```

No comando `lauren audit`, o Intelligence Engine forma o inventário local antes do primeiro ciclo. Se a priorização por IA estiver habilitada, a sugestão chega ao Planner antes da primeira atribuição. O processamento local atualiza o painel com os resultados de cada item. O diálogo com o especialista e o reteste pertencem ao fluxo supervisionado.

</details>

<details>
<summary>Consultar as nove camadas, os arquivos e o estágio de implementação</summary>

| Camada | Responsabilidade e implementação | Estado |
| --- | --- | --- |
| Intelligence Engine | `engine.py` coordena comandos e transações no Python. `automatic.go` conduz o ciclo local da CLI Go. | Implementada |
| Planner | `planner.py` e `planner.go` decidem a próxima tarefa. `selection.go` propõe controles conforme o inventário. | Implementada |
| Dual Graph | `memory.py` e projeções sobre eventos SQLite persistem relacionamentos e histórico por projeto e auditoria. | Implementada |
| Workers | `workers.py` seleciona os 21 perfis em `agents/workers/`. O agente escolhido ou um revisor executa a análise especializada. | Parcial |
| Evidence | `evidence.py` registra evidências, achados, metadados HTTP minimizados e validações. | Implementada |
| Tool Adapters | `adapters.py` oferece três verificações locais opcionais e isoladas. As demais ferramentas entram por evidência revisada. | Parcial |
| LLM Providers | `providers.py` troca pacotes JSON com o revisor. `provider.go` integra OpenAI e Ollama para priorização opcional. | Parcial |
| State Machine | `state_machine.py` controla pausa, retomada, atribuições e decisões de aprovação. | Implementada |
| Observability | `observability.py` calcula cobertura e reservas. A CLI Go atualiza o painel após cada resultado persistido. | Implementada |

No protocolo supervisionado, cada chamada de `plan` atribui até uma tarefa. O cliente conduz o ciclo e pode distribuir tarefas independentes respeitando os limites. A CLI valida os retornos. As reservas de tokens são estimativas de planejamento. A medição do consumo faturado está pendente. Em `lauren audit` o ciclo local segue automaticamente até o relatório, sem executar o projeto ou aplicar correções.

Para mudar de provedor, implemente o [contrato de entrada e retorno](.agents/skills/security-audit/references/planner-loop.md). Para trocar uma ferramenta, preserve o resultado normalizado e o isolamento do adaptador. O controle de estado vincula cada operação à auditoria. A observabilidade usa os mesmos eventos para explicar decisões e mostrar os controles pendentes.

</details>

O [ensaio de capacidade](RESULTADOS.md#medição-de-capacidade) processou 10.000 unidades sintéticas com um pool de até quatro threads em um host. O [modelo de escala](.agents/skills/security-audit/references/scale.md) limita os lotes, serializa trabalho no mesmo ativo virtual e confere a integridade após falhas simuladas.

## Referência para agentes e mantenedores

| Tarefa | Onde começar |
| --- | --- |
| Escolher a Skill e o escopo | [Desenvolvimento seguro](.agents/skills/secure-code/SKILL.md) · [Auditoria](.agents/skills/security-audit/SKILL.md) · [Roteamento por tarefa](docs/capabilities.md) |
| Planejar e validar o retorno do especialista | [Planner e contratos](.agents/skills/security-audit/references/planner-loop.md) · [Perfis dos Workers](.agents/skills/security-audit/agents/workers/) · [Contrato de execução](.agents/skills/security-audit/references/runtime.json) |
| Relacionar fontes, achados e retestes | [Dual Graph](.agents/skills/security-audit/references/dual-graph.md) · [Evidências](.agents/skills/security-audit/references/evidence-management.md) · [Severidade](.agents/skills/security-audit/references/severity-classification.md) |
| Conferir implementação e limitações | [Arquitetura](.agents/skills/security-audit/references/architecture.md) · [Cobertura Go](RESULTADOS.md#revisão-e-aprovação-na-versão-124) · [Pendências](CHECKLIST.md) · [Contribuição](CONTRIBUTING.md) |

Para acompanhar uma tarefa do `init` aos relatórios, abra o [roteiro de revisão supervisionada de uma API](examples/supervised-audit.md). O exemplo inclui o pacote do Worker e uma resposta JSON fictícia.

<details>
<summary>Ver a estrutura dos diretórios e os módulos de cada motor</summary>

```text
README.md e README.en.md
docs/                         Instalação, compatibilidade e publicação
examples/                     Quatro cenários sintéticos reproduzíveis
plugin/                       Manifesto e ícone
tools/                        Validação, empacotamento e visibilidade
.github/workflows/            Testes do motor, do Go e da instalação
go.mod e *.go                 Motor Go e testes do protocolo compartilhado
automatic.go                  Ciclo automático, painel e relatórios
discovery.go e selection.go   Inventário e seleção de controles
provider.go                   Priorização opcional por IA
cmd/lauren/main.go            Entrada da CLI Go
dist/                         Distribuições versionadas e checksums
.agents/skills/secure-code/   Guardrails para desenvolvimento
.agents/skills/security-audit/
├── SKILL.md                  Instruções para agentes compatíveis
├── agents/
│   ├── planner.md            Delegação e supervisão
│   └── workers/              21 perfis especializados
├── references/               Critérios, contratos e guias de revisão
├── scripts/
│   ├── engine.py             Entrada da CLI
│   ├── checklist.py          Projeção de testes KitSpec
│   ├── controls.py           Cinco verificações prioritárias
│   ├── contracts.py          Contratos defensivos e gerador de regressão
│   ├── language_review.py    Perfis e conclusão de etapas por linguagem
│   ├── analysis.py           Hipóteses e cenários de risco
│   ├── organization.py       Controles organizacionais
│   ├── distributed.py        Modelos de eventos e transações
│   ├── workload.py           Medição local de filas, lotes e recuperação
│   ├── planner.py            Planejamento
│   ├── memory.py             Histórico e integridade
│   ├── workers.py            Especialistas e ferramentas permitidas
│   ├── evidence.py           Achados e revalidação
│   ├── state_machine.py      Transições e aprovação
│   ├── observability.py      Métricas, cobertura e relatórios
│   ├── adapters.py           Isolamento e execução de ferramentas
│   ├── providers.py          Contrato de comunicação
│   ├── dependency-audit.sh   Dependências
│   ├── secrets-audit.sh      Segredos
│   └── static-analysis.sh    Regra estática de Python
└── tests/                    Testes de integração simulados
```

</details>

### Dependências e validação

- O motor Python usa a biblioteca padrão e grava um SQLite privado fora do projeto. O modo Go mantém o estado em JSON com gravação atômica e bloqueio local. Dispensa servidor e conta de provedor para o fluxo manual.
- Os três adaptadores Bash são opcionais. Exigem Linux com Bubblewrap funcional e, conforme o controle, Semgrep, Gitleaks ou Trivy com base offline. Uma ferramenta ausente gera uma limitação registrada. [Limites e isolamento](.agents/skills/security-audit/references/infrastructure-security.md)
- Para conferir o motor, execute `python3 -B -m unittest discover -s .agents/skills/security-audit/tests -v`. Os testes usam projetos fictícios, entradas simuladas e diretórios temporários.

### Distribuição

[Plugin 1.2.4 em ZIP](dist/lauren-security-intelligence-1.2.4.zip) · [SHA-256](dist/lauren-security-intelligence-1.2.4.zip.sha256) · [Histórico de versões](CHANGELOG.md)

[Catálogo no Skills.sh](https://skills.sh/mourapessoa/security-audit-lauren) · [secure-code](https://skills.sh/mourapessoa/security-audit-lauren/secure-code) · [security-audit](https://skills.sh/mourapessoa/security-audit-lauren/security-audit)

O ZIP do plugin reúne as duas Skills. A submissão ao diretório da OpenAI continua pendente. Consulte o [guia de distribuição](docs/distribution.md).
