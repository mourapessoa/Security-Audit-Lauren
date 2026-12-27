# Lauren Security Intelligence

**Skill de segurança para o FDE, Forward Deployed Engineer**

[English](README.en.md) · [Instalação](docs/installation.md) · [Compatibilidade](docs/compatibility.md) · [Resultados](RESULTADOS.md) · [Exemplos](docs/capabilities.md) · [Distribuição](docs/distribution.md)

A **security-audit** reúne práticas de segurança que um FDE precisa aplicar enquanto desenvolve e integra software no ambiente do cliente. Você descreve a mudança e o que autoriza revisar. A skill organiza o trabalho, associa cada conclusão à evidência que a sustenta e indica o que corrigir ou confirmar antes da entrega.

![Agente robótico com boné da Lauren ao lado de duas matrizes de permissões. No laboratório, o FDE identifica um acesso indevido em seis cenários e confirma que os seis passam após a correção.](docs/assets/agente-lauren-fde.png)

No [exemplo de laboratório](examples/authorization-matrix/), um gerente conseguia consultar pedidos de outra organização. Com a **security-audit**, o FDE registra a decisão incorreta e repete os seis testes após a correção. O [teste automatizado](.agents/skills/security-audit/tests/test_engine.py#L66-L123) confirma que o histórico preserva a falha original e a evidência do reteste.

Se a entrega também incluir a exportação de pedidos, o FDE pode ampliar a revisão para conferir quais dados pessoais a API retorna, qual biblioteca gera o arquivo, quem tem acesso ao bucket e por quanto tempo ele guarda os dados. Cada especialista usa o contexto já registrado pelos demais.

[Plugin 1.2.1 em ZIP](dist/lauren-security-intelligence-1.2.1.zip) · [SHA-256](dist/lauren-security-intelligence-1.2.1.zip.sha256) · [Histórico de versões](CHANGELOG.md)

[Catálogo no Skills.sh](https://skills.sh/mourapessoa/security-audit-lauren) · [secure-code](https://skills.sh/mourapessoa/security-audit-lauren/secure-code) · [security-audit](https://skills.sh/mourapessoa/security-audit-lauren/security-audit)

Para usar as duas Skills no Codex, siga a [instalação rápida](#instalação-rápida). O ZIP contém o plugin para distribuição. A submissão ao diretório da OpenAI continua pendente.

## Escolha uma skill

| Se você está… | Invoque | Resultado |
| --- | --- | --- |
| Escrevendo ou alterando uma funcionalidade | [`$secure-code`](.agents/skills/secure-code/SKILL.md) | Guardrails para autenticação, dados, pagamentos, IA e implantação antes do PR. |
| Revisando uma entrega ou revalidando correções | [`$security-audit`](.agents/skills/security-audit/SKILL.md) | Checklist executável, evidências, correlação, relatórios e reteste. |

## Instalação rápida

### Auditar um projeto com um comando

Baixe [Lauren 1.2.1 para Linux x86-64](dist/lauren-go-1.2.1-linux-amd64.zip), confira o [SHA-256](dist/lauren-go-1.2.1-linux-amd64.zip.sha256) e extraia em uma pasta fora do projeto. Inclua essa pasta no `PATH`. Se preferir, use o caminho absoluto do executável. O pacote inclui a Skill e roda sem Python, Node.js ou compilador. Também há [fontes para compilar offline](dist/lauren-go-1.2.1-source.zip).

Na raiz de **um projeto local cuja leitura integral esteja autorizada**, execute

```sh
lauren audit .
```

A CLI inventaria a árvore, identifica indícios de tecnologias e seleciona controles com justificativas. O Planner processa um item por vez e salva os resultados em `~/.lauren`. O painel no terminal mostra progresso, verificações aprovadas, itens em revisão, evidências e correções verificadas. Ao final, o relatório explica cada resultado e indica o próximo passo.

| Quero | Comando |
| --- | --- |
| Experimentar com dados fictícios | `lauren demo` |
| Ampliar o roteiro e receber JSON | `lauren audit . --depth expert --format json` |
| Retomar uma execução interrompida | `lauren audit . --audit ID --resume` |
| Pedir priorização ao Ollama local | `lauren audit . --provider ollama --model NOME --allow-ai` |
| Pedir priorização à OpenAI | `lauren audit . --provider openai --model NOME --allow-ai` |

**Como ler o resultado.** `100%` significa que o checklist selecionado foi processado. Há oito verificações locais objetivas, aplicadas conforme a stack. Um arquivo de teste presente, por exemplo, comprova só a presença do artefato. Regras de negócio, autorização e outros controles que dependem de prova adicional ficam em `NEEDS_REVIEW`. Use a Skill com o escopo específico para aprofundar esses itens. O pacote `npx skills` instala as instruções. O executável `lauren` vem na distribuição Go acima.

Se tiver autorização para arquivos específicos, use o fluxo supervisionado no Codex. Por exemplo, peça

> $security-audit Use o motor Go com política go-only. Revise apenas orders.go e go.mod da fixture autorizada. Verifique se um erro de commit chega ao chamador. Preserve o projeto e registre as limitações.

O padrão é offline. Com aprovação explícita, a IA recebe os identificadores dos controles selecionados e pode sugerir sua ordem. A OpenAI requer `OPENAI_API_KEY` no ambiente. [Configuração, privacidade e limites](docs/go.md) · [Exemplo reproduzível](examples/audit-cli.md) · [Cobertura dos testes Go](RESULTADOS.md#cli-go-na-versão-121)

### Instalação das duas Skills pela CLI

No projeto em que deseja usar as Skills, confira a origem e instale só o que precisar. Use Git, Node.js 22.20+ e npm com `npx`. O exemplo copia as duas Skills da versão [v1.2.1](https://github.com/mourapessoa/Security-Audit-Lauren/tree/v1.2.1) para o projeto atual.

```sh
npx skills@1.12.2 add mourapessoa/Security-Audit-Lauren --list
npx skills@1.12.2 add mourapessoa/Security-Audit-Lauren@v1.2.1 --skill security-audit --skill secure-code --agent codex --project --copy
```

Depois, peça `$security-audit Revise apenas as mudanças deste PR. Verifique o isolamento por cliente e indique o que não conseguiu comprovar.` Para aplicar os critérios antes de editar, use `$secure-code`. Consulte o [guia de instalação](docs/installation.md) para escolher outra versão, instalar manualmente ou usar outro agente.

## Checklists executáveis

- [checklist-bigtry · 300 itens](.agents/skills/security-audit/references/checklist-bigtry.md) reúne controles técnicos, organizacionais e distribuídos, com atenção especial às cinco prioridades.
- [big-checklistTry-down · mais 100 itens](.agents/skills/security-audit/references/big-checklistTry-down.md) cobre lacunas em delegação, cópias restauradas, dados derivados, agentes, transições e retirada de ativos.

Cada item tem ID e uma frase explicando o motivo da verificação. Peça `$security-audit Use bigtry e bigtry-down neste escopo. Registre cada controle individualmente e sinalize as evidências que faltarem.` Defina o escopo e o orçamento antes de iniciar. No `init` supervisionado use `"checks":["bigtry","bigtry-down"]`. As caixas do Markdown são o roteiro. O estado individual fica no SQLite do Python ou no JSON do Go. [Configuração e limites](.agents/skills/security-audit/references/planner-loop.md)

[Plano de verificação e pendências](CHECKLIST.md) · [Resultados medidos no laboratório](RESULTADOS.md)

## Comece aqui

1. Coloque a pasta [security-audit](.agents/skills/security-audit/) em `.agents/skills/` na raiz do projeto que você desenvolve. Se já estiver usando este repositório, a pasta está no lugar certo.
2. Abra o projeto no Codex. Digite `$security-audit` e descreva a mudança, os arquivos autorizados, o ambiente e as restrições.
3. Para manter histórico entre sessões, indique uma pasta privada de estado fora do projeto. Em Linux, escolha o supervisor Go com estado JSON ou o motor Python 3.10+ com SQLite. O exemplo executável abaixo funciona também em um terminal sem modelo de IA.

```text
$security-audit Revise a exportação de pedidos antes do PR. Autorizo somente
a leitura de src/export.py, api/openapi.yaml, requirements.txt e infra/bucket.tf.
Verifique isolamento por cliente, minimização de dados, dependências e acesso
ao bucket. Use apenas exemplos fictícios. Guarde a memória em um diretório
privado fora do projeto. Entregue os dois relatórios e aguarde antes de corrigir.
```

Troque os caminhos pelos arquivos da sua mudança. Para uma revisão curta, limite o pedido a um controle e um componente. Em um projeto com mais de um cliente, reserve um diretório de estado por cliente e ambiente.

### O que você recebe

| Durante a entrega | O que conferir |
| --- | --- |
| Planejamento | Objetivo, lista de ativos, arquivos permitidos, controles, prioridades e lacunas. |
| Revisão técnica | Por que cada tarefa existe, quem a recebeu, quais evidências foram observadas e quais conclusões ainda dependem de confirmação. |
| Relatório executivo | Quantos riscos permanecem abertos, quais são os ativos afetados, cobertura e distribuição por severidade. |
| Relatório técnico | Localização, impacto, evidência, ferramenta, recomendação, histórico e resultado dos retestes. |

**Exemplo fictício.** A política do bucket exige acesso restrito, mas o plano de infraestrutura consultado omite a política efetiva. O Worker de Cloud registra a lacuna como “Necessita validação”. A equipe pode fornecer uma exportação sanitizada da política e solicitar uma nova verificação. A falta de um arquivo, por si só, não confirma exposição pública.

Para acompanhar a execução, peça “mostre a cobertura por ativo e as pendências”. Para retomar, informe o projeto, a pasta de estado e o ID da auditoria. Após uma correção, peça “revalide apenas o achado de ID informado usando a revisão corrigida”. O histórico anterior fica disponível para comparação.

## Práticas reunidas

| Parte da entrega | Controles cobertos |
| --- | --- |
| Código e frontend | Autenticação, sessões, injeções, navegador, segredos, consultas e isolamento de dados. |
| APIs e regras de negócio | Permissões por objeto, função e campo, webhooks, pagamentos, limites, idempotência e replay. |
| Cadeia de fornecimento | Lockfiles, dependências transitivas, versões, avisos de segurança e correções disponíveis. |
| Implantação e operação | IAM, cloud, containers, Kubernetes, redes, inventários autorizados, backups e observabilidade. |
| Privacidade e aplicações especializadas | LGPD, mobile, IoT, aplicações com IA, RAG e permissões de agentes. |

A primeira revisão é estática e preserva os arquivos do projeto. OSINT, rede e pentest entram pela análise de inventários e relatórios autorizados já disponíveis. O motor não envia tráfego ao alvo. Aplique correções somente após autorização específica e revalide cada achado. Consulte o [checklist por controle](.agents/skills/security-audit/references/vulnerability-checklist.md).

## A funcionalidade ficou pela metade?

Uma operação pode começar bem e retornar sucesso antes da confirmação ou sair por erro sem compensar uma escrita. Peça ao agente que identifique a última etapa comprovada. Inclua os caminhos autorizados para ativar os perfis.

```text
$security-audit Revise somente api/orders.go e jobs/Sync.kt.
Confira a finalização das transações e a saída por cancelamento.
Aprofunde apenas etapas com sinal técnico. Registre lacunas e siga para
os outros itens. Use só leitura e apresente o checklist complementar.
```

| Arquivos | Exemplos de pontos que o agente confere |
| --- | --- |
| [Go](.agents/skills/security-audit/references/go-rust.md#go) | Erros, contexto, Commit, rollback e encerramento de goroutines |
| [Rust](.agents/skills/security-audit/references/go-rust.md#rust) | Result, Drop, cancelamento de futuros, blocos unsafe e features |
| [Kotlin](.agents/skills/security-audit/references/kotlin-java.md#kotlin) | Nulabilidade, coroutines, Flow e transações com suspensão |
| [Java](.agents/skills/security-audit/references/kotlin-java.md#java) | Fechamento de recursos, exceções, tarefas assíncronas, contexto de identidade e JDBC |

O motor seleciona 7 critérios por linguagem a partir dos nomes de arquivos autorizados. O revisor confronta a obrigação com o trecho e as evidências. Se uma etapa obrigatória estiver parcial ou ausente, o Planner conduz **5 a 10 passagens** diferentes, com teto padrão de 10. Pode parar antes ao confirmar um achado, encontrar um bloqueio, concluir que o ponto é inaplicável ou ficar sem evidência para continuar. Uma anotação TODO sozinha fica como pista.

O Planner prioriza os demais controles disponíveis e monta uma lista de refinamento para os pontos sinalizados. O limite é de **100 itens complementares por auditoria**, com pendências explícitas. Os checklists BigTry continuam independentes. O [protocolo e os exemplos de entrada](.agents/skills/security-audit/references/planner-loop.md#etapas-incompletas-por-linguagem) mostram como retomar a revisão. A identificação é assistida por evidências do revisor. A CLI não compila nem executa a aplicação.

## Cinco verificações prioritárias

A operação `verify` compara decisões e invariantes sobre amostras fornecidas. Os [testes de aceitação](.agents/skills/security-audit/tests/test_engine.py) exercitam estes casos.

| Prioridade | Exemplo de resultado verificado em laboratório |
| --- | --- |
| Authorization Matrix | Seis decisões por papel e vínculo ao pedido. A autorização inicial diverge uma vez. A versão corrigida atende às seis decisões. |
| Cross-layer Analysis | Um trace atravessa frontend, gateway, API, serviço e banco. A divergência no serviço é distinguida de uma camada ausente. |
| Business Logic | Detecta divergência de preço, reembolso, saldo e duplicidade de efeitos na fixture. |
| Distributed Race Conditions | Duas, quatro e oito threads disputam uma unidade em memória. A versão atômica concede apenas uma reserva. |
| AI Agent Security | Confere permissões, origem de instruções e aprovação de efeitos. A CLI recusa Worker incompatível e adaptador sem permissão. |

### Demonstração das cinco prioridades

Na raiz, execute `python3 -B .agents/skills/security-audit/tests/demo.py`. O laboratório cria pedidos fictícios, registra a divergência de autorização, retoma o trabalho após uma pausa e termina os outros quatro controles. Em seguida, aplica a versão corrigida da regra na fixture e reavalia as seis decisões. A saída JSON inclui relatório inicial, relatórios finais, painel e sete evidências. O diretório de estado é temporário.

A [matriz de cobertura avançada](RESULTADOS.md#matriz-de-cobertura-avançada) descreve 20 contratos executáveis adicionais. Para eles, o supervisor pode [gerar um teste de regressão](.agents/skills/security-audit/references/planner-loop.md#comparadores-de-contratos-e-regressões) a partir de duas amostras verificadas.

## Como acompanhar uma avaliação

Peça ao Codex “mostre os controles ainda sem evidência e as correções pendentes”. No modo Go, `audit` mostra o progresso em tempo real e `report` recupera o resultado. Na CLI Python, consulte `matrix` para verificar cada controle, `dashboard` para ver execuções, tempos e alertas, `evidence` para localizar as provas de cada achado e `replay` para reconstruir um ponto do histórico. Veja o [protocolo de consulta](.agents/skills/security-audit/references/planner-loop.md#consultas-de-acompanhamento).

O [ensaio de capacidade](RESULTADOS.md#medição-de-capacidade) processou 10.000 unidades sintéticas com um pool de até quatro threads em um host. O [modelo de escala](.agents/skills/security-audit/references/scale.md) limita os lotes, serializa trabalho no mesmo ativo virtual e confere a integridade após falhas simuladas.

## Duas fases com progresso independente

O **Checklist Execution Engine** materializa os controles em formato inspirado em KitSpec. O Planner escolhe uma tarefa por vez ou atribui tarefas independentes até o limite configurado. Durante a avaliação, um achado é gravado com suas evidências e o checklist continua. `assessment-report` preserva a fotografia da fase A. Erros operacionais não viram achados.

Na fase B, `FINDING_REMEDIATION`, cada achado passa por análise, proposta, decisão do operador e reteste. A tentativa inconclusiva preserva o último risco confirmado. Uma correção verificada mantém o registro histórico do teste que falhou. Veja [protocolo da CLI](.agents/skills/security-audit/references/planner-loop.md) e [reteste](.agents/skills/security-audit/references/evidence-management.md).

O **Deep Security Analysis Engine** registra a condição principal em `STANDARD`, acrescenta variações e limites em `DEEP`, o padrão, e pede relações e impacto conjunto em `EXPERT`. O especialista propõe hipóteses com origem e evidência. O Planner prioriza subtestes e evita repetições. A avaliação do conteúdo é supervisionada pelo FDE.

## Unified Security Intelligence

- **Technical Security Assessment** analisa os artefatos autorizados da mudança. [Controles técnicos](.agents/skills/security-audit/references/vulnerability-checklist.md)
- **Organizational Security Assessment** verifica 15 categorias de IAM a continuidade, distinguindo política, implantação, operação, eficácia e ausência de evidência. Use aliases de funções. [Organizational Security Intelligence](.agents/skills/security-audit/references/organizational-security.md)
- **Attack Scenario Intelligence** relaciona achados de autorização, back-office, contas, integrações, privacidade, detecção e sistemas distribuídos. Regras de coocorrência produzem cenários teóricos. A revisão de um cenário sustentado exige vínculos observados. A confirmação do efeito conjunto exige prova independente. Os achados são contados uma vez. [Regras de correlação](.agents/skills/security-audit/references/attack-scenarios.md)
- **Distributed Systems Security Intelligence** modela filas, timeouts, concorrência e falhas parciais com dados sintéticos. O System Behavior Graph projeta relações e traces documentados no mesmo diário. A simulação de escala agrupa operações por segundo virtual. [Contratos distribuídos](.agents/skills/security-audit/references/distributed-security.md) e [limites de escala](.agents/skills/security-audit/references/scale.md)

## Como funciona o Security Intelligence Engine

O objetivo é transformar um pedido de auditoria em um processo coordenado, verificável e reproduzível. A skill orienta o Codex na interpretação do pedido. O código mantém o estado, aplica limites e produz os relatórios. A arquitetura usa como referência conceitual o planejamento central e os dois grafos descritos publicamente pelo [ARTEX](https://github.com/pnw-labs/ARTEX_public).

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

### Os quatro pilares

1. O **Planner** consulta o escopo, as decisões e os controles pendentes. Só ele cria tarefas. A cada retorno, decide entre priorizar outro controle, verificar uma suspeita, aguardar ou encerrar.
2. Os **Workers** recebem uma atribuição delimitada e os resultados relevantes. O especialista em APIs, por exemplo, pode registrar que o serviço de exportação depende do bucket já autorizado.
3. **Evidence** exige referências técnicas para os achados, distingue hipóteses de fatos verificados e relaciona os retestes à descoberta original.
4. O **Dual Graph** associa ativos e relações no Asset Graph a tarefas, evidências e decisões no Exploration Graph. Na próxima rodada, o Planner reavalia a prioridade dos ativos relacionados.

### As nove camadas e seu estágio atual

| Camada | Responsabilidade e implementação | Estado |
| --- | --- | --- |
| Intelligence Engine | `engine.py` coordena comandos e transações no Python. `automatic.go` conduz o ciclo local da CLI Go. | Implementada |
| Planner | `planner.py` e `planner.go` decidem a próxima tarefa. `selection.go` propõe controles conforme o inventário. | Implementada |
| Dual Graph | `memory.py` e projeções sobre eventos SQLite persistem relacionamentos e histórico por projeto e auditoria. | Implementada |
| Workers | `workers.py` seleciona os 21 perfis em `agents/workers/`. O Codex ou um revisor executa a análise especializada. | Parcial |
| Evidence | `evidence.py` registra evidências, achados, metadados HTTP minimizados e validações. | Implementada |
| Tool Adapters | `adapters.py` oferece três verificações locais opcionais e isoladas. As demais ferramentas entram por evidência revisada. | Parcial |
| LLM Providers | `providers.py` troca pacotes JSON com o revisor. `provider.go` integra OpenAI e Ollama para priorização opcional. | Parcial |
| State Machine | `state_machine.py` controla pausa, retomada, atribuições e decisões de aprovação. | Implementada |
| Observability | `observability.py` calcula cobertura e reservas. A CLI Go atualiza o painel após cada resultado persistido. | Implementada |

No protocolo supervisionado, cada chamada de `plan` atribui até uma tarefa. O Codex ou outro cliente conduz o ciclo e pode distribuir tarefas independentes respeitando os limites. A CLI valida os retornos. As reservas de tokens são estimativas de planejamento. A medição do consumo faturado está pendente. Em `lauren audit` o ciclo local segue automaticamente até o relatório, sem executar o projeto ou aplicar correções.

Para mudar de provedor, implemente o [contrato de entrada e retorno](.agents/skills/security-audit/references/planner-loop.md). Para trocar uma ferramenta, preserve o resultado normalizado e o isolamento do adaptador. O controle de estado vincula cada operação à auditoria. A observabilidade usa os mesmos eventos para explicar decisões e mostrar os controles pendentes.

## Experimente com dados fictícios

O exemplo usa Bash e Python. Ele cria uma pasta temporária e registra uma revisão fictícia de um contrato de API. Execute na raiz deste repositório. O estado fica em `$demo/estado` para consulta.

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

O resultado esperado é uma tarefa concluída, um controle aprovado e zero achados confirmados na amostra. Para ver decisões use `history` com `{"kind":"Decision"}` na entrada padrão. Para avaliar a situação de outro ativo, consulte seu histórico e suas limitações antes de concluir sobre o ambiente.

## Instalação, dependências e validação

- O motor Python usa a biblioteca padrão e grava um SQLite privado fora do projeto. O modo Go mantém o estado em JSON com gravação atômica e bloqueio local. Dispensa servidor e conta de provedor para o fluxo manual.
- Os três adaptadores Bash são opcionais. Exigem Linux com Bubblewrap funcional e, conforme o controle, Semgrep, Gitleaks ou Trivy com base offline. Uma ferramenta ausente gera uma limitação registrada. [Limites e isolamento](.agents/skills/security-audit/references/infrastructure-security.md)
- Para conferir o motor, execute `python3 -B -m unittest discover -s .agents/skills/security-audit/tests -v`. Os testes usam projetos fictícios, entradas simuladas e diretórios temporários.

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
├── SKILL.md                  Instruções para o Codex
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

Consulte a [entrada da skill](.agents/skills/security-audit/SKILL.md) para conduzir uma revisão e a [arquitetura](.agents/skills/security-audit/references/architecture.md) para entender os limites de confiança e os pontos de extensão.
