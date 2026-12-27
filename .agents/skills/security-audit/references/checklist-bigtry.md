# checklist-bigtry · 300 verificações individuais

Para uma revisão ampla, crie uma avaliação com a seleção `checks: ["bigtry"]`. Os primeiros 126 itens percorrem o catálogo técnico, organizacional e distribuído. Os demais detalham variantes e fronteiras de confiança.

Cada linha contém um ID estável, o controle de origem, a verificação e seu motivo. O agente deve examinar cada linha, registrar resultado e referência de evidência ou justificar individualmente a falta de acesso ou a inaplicabilidade. As caixas são um roteiro de leitura. O estado real fica no SQLite da auditoria, consultável com `checklist`.

O código de origem identifica o grupo. Uma aprovação exige observar o critério específico da linha. Use somente artefatos autorizados ou dados sintéticos. [Execução e retomada](planner-loop.md)


## Autenticação e autorização

- [ ] **BT-001** `auth.password` · Conferir Argon2id, custo, sal e migração de bcrypt legado. O custo do hash limita a exposição de senhas armazenadas.
- [ ] **BT-002** `auth.rate` · Revisar limites por conta e origem, expiração e alertas de força bruta. Tentativas repetidas podem comprometer a conta e indisponibilizar o login.
- [ ] **BT-003** `auth.reset` · Conferir validade, vinculação ao solicitante, uso único e invalidação. Um link antigo pode continuar dando acesso após a recuperação.
- [ ] **BT-004** `auth.mfa` · Comparar perfis, recuperação e alterações de fatores. Uma exceção de recuperação pode remover a proteção do segundo fator.
- [ ] **BT-005** `auth.token` · Verificar emissor, audiência, expiração, revogação e renovação. Um token válido para um serviço pode ser impróprio para outro.
- [ ] **BT-006** `auth.session` · Conferir rotação após login, expiração, logout, revogação e proteção contra fixação ou sequestro. Uma sessão antiga pode sobreviver à troca de credenciais.
- [ ] **BT-007** `auth.access` · Conferir matriz RBAC ou ABAC por usuário, organização e operação. Direitos herdados podem contrariar a função efetiva do usuário.
- [ ] **BT-008** `auth.admin` · Comparar rotas, painéis e APIs de manutenção com perfis aprovados. Uma operação administrativa exige garantia maior que uma sessão comum.

## APIs e integrações

- [ ] **BT-009** `api.auth` · Revisar política de cada método sensível, versão e rota alternativa. Versões alternativas da API podem aplicar políticas diferentes.
- [ ] **BT-010** `api.object` · Comparar política de propriedade e testes negativos sintéticos por objeto. Um identificador sozinho não comprova propriedade.
- [ ] **BT-011** `api.tenant` · Revisar fronteiras de organização, tenant, usuário, cache e listagem. O mesmo papel pode existir em organizações diferentes.
- [ ] **BT-012** `api.function` · Comparar funções administrativas e comuns, inclusive métodos alternativos. Visibilidade de menu não controla a autorização da operação.
- [ ] **BT-013** `api.internal` · Reconciliar inventário de painéis legados com autorização, implantação e donos. Painéis esquecidos podem conservar privilégios sem revisão.
- [ ] **BT-014** `api.fields` · Comparar schema de entrada e projeções de saída por papel. Campos internos podem alterar permissões ou revelar dados privados.
- [ ] **BT-015** `api.payload` · Revisar tipos, parâmetros, limites de tamanho e conteúdo aceito. Tipos e tamanhos ambíguos geram decisões inconsistentes entre serviços.
- [ ] **BT-016** `api.rate` · Analisar cotas por operação, usuário e tenant. Uma única operação pode consumir a capacidade compartilhada.
- [ ] **BT-017** `api.cors` · Conferir origens, credenciais e métodos configurados. O navegador precisa distinguir quais origens recebem respostas privadas.
- [ ] **BT-018** `api.webhook` · Revisar autenticação do emissor, assinatura, validade temporal e deduplicação. Uma notificação repetida pode alterar o estado duas vezes.
- [ ] **BT-019** `api.errors` · Comparar respostas sanitizadas e telemetria de diagnóstico. Mensagens de diagnóstico podem incluir dados da requisição.
- [ ] **BT-020** `api.integration` · Examinar confiança entre serviços, schema recebido e direitos delegados. Uma integração amplia a fronteira de confiança além do sistema local.

## Interpretação de dados

- [ ] **BT-021** `injection.sql` · Conferir parâmetros vinculados em consultas e identificadores permitidos. O driver precisa tratar cada valor como dado.
- [ ] **BT-022** `injection.nosql` · Conferir esquema de operadores e tipos de filtros. Filtros estruturados podem mudar o significado da consulta.
- [ ] **BT-023** `injection.command` · Revisar APIs estruturadas de processo e a origem de argumentos. O interpretador pode confundir argumentos recebidos com instruções.
- [ ] **BT-024** `injection.ldap` · Comparar tratamento de filtros e nomes com a biblioteca indicada. A sintaxe de diretório exige tratamento específico para cada contexto.
- [ ] **BT-025** `injection.template` · Verificar separação entre modelos aprovados e dados. Um modelo de apresentação pode alcançar objetos internos da aplicação.
- [ ] **BT-026** `injection.xss` · Verificar saída HTML, atributos, URL e DOM em cada contexto. O contexto define como o navegador interpreta o conteúdo.
- [ ] **BT-027** `injection.ssrf` · Conferir a política de destinos e redirecionamentos permitidos. O servidor possui acesso de rede diferente do navegador.
- [ ] **BT-028** `injection.path` · Revisar normalização e confinamento de caminhos, incluindo links. O armazenamento pode conter informações de outros clientes.
- [ ] **BT-029** `injection.deserialize` · Comparar formato de dados, versão e tipos permitidos. Tipos reconstruídos podem acionar comportamentos além do contrato.
- [ ] **BT-030** `code.validation` · Comparar validação, sanitização, valores nulos e limites entre camadas. Interfaces distintas podem enviar o mesmo valor em formatos diferentes.
- [ ] **BT-031** `code.process` · Verificar chamadas de processos e argumentos estruturados. Chamadas auxiliares herdam permissões do processo de origem.

## Navegador e frontend

- [ ] **BT-032** `web.csrf` · Revisar mudanças de estado, origem e proteção de requisições autenticadas por cookie. O navegador pode enviar cookies sem uma decisão consciente do usuário.
- [ ] **BT-033** `web.redirect` · Conferir retornos de autenticação e URLs de destino. Um destino inesperado compromete a confiança no fluxo de retorno.
- [ ] **BT-034** `web.transport` · Conferir redirecionamento HTTPS, escopo de HSTS e terminação TLS. Uma exceção de transporte deixa sessões fora do canal protegido.
- [ ] **BT-035** `frontend.storage` · Revisar contratos de build, API keys, tokens e LocalStorage por classe de dado. O usuário recebe integralmente o código distribuído ao cliente.
- [ ] **BT-036** `frontend.cookie` · Conferir HttpOnly, Secure, SameSite, domínio e duração. Atributos do cookie determinam quando a sessão é enviada ou lida.
- [ ] **BT-037** `frontend.csp` · Revisar origens, scripts e restrições de enquadramento. Enquadramento não autorizado pode ocultar o contexto de uma ação.
- [ ] **BT-038** `frontend.maps` · Avaliar política de publicação e permissão de leitura. Mapas públicos podem revelar detalhes internos do build.
- [ ] **BT-039** `frontend.trust` · Comparar validações locais e garantias do servidor. Uma decisão apenas visual não protege a regra do servidor.

## Banco, segredos e dependências

- [ ] **BT-040** `data.access` · Revisar exposição, autenticação, credenciais e privilégios mínimos. Uma única conta de banco pode concentrar privilégios de vários serviços.
- [ ] **BT-041** `data.tenant` · Revisar políticas de linha, propriedade e filtros obrigatórios. Consultas auxiliares também precisam preservar o dono de cada registro.
- [ ] **BT-042** `data.query` · Conferir parametrização em relatórios e consultas auxiliares. Relatórios costumam ter caminhos próprios de consulta.
- [ ] **BT-043** `data.backup` · Examinar acesso, restauração e proteção de dados sensíveis. Cópias mantêm dados mesmo depois de mudanças na base principal.
- [ ] **BT-044** `data.audit` · Revisar evidências de acesso a campos críticos e alterações de privilégios. Uma trilha íntegra permite atribuir alterações privilegiadas.
- [ ] **BT-045** `secrets.source` · Conferir alertas sanitizados de API keys, senhas, tokens publicados, .env e chaves privadas. Um arquivo removido pode continuar disponível no histórico.
- [ ] **BT-046** `secrets.logs` · Conferir exemplos sintéticos de mascaramento e política de logs. Logs circulam por sistemas com permissões distintas das fontes.
- [ ] **BT-047** `secrets.production` · Comparar defaults, depuração, permissões e referências ao cofre. Um padrão de desenvolvimento pode persistir em produção.
- [ ] **BT-048** `dependencies.versions` · Correlacionar lockfile e inventário direto e transitivo com avisos aplicáveis. Uma versão transitiva pode estar presente no artefato final.
- [ ] **BT-049** `dependencies.integrity` · Verificar integridade, lockfile ausente ou divergente e origem de pacotes suspeitos. A origem determina qual componente entra no build.
- [ ] **BT-050** `dependencies.usage` · Revisar versões antigas, dependências sem uso e ambiente de execução. Bibliotecas sem uso ainda podem estar incluídas na entrega.

## Superfície, operação e cloud

- [ ] **BT-051** `osint.inventory` · Reconciliar domínios, DNS, subdomínios e serviços documentados. Ativos sem responsável ficam fora da manutenção regular.
- [ ] **BT-052** `network.services` · Comparar inventário de serviços, protocolos e firewall fornecido. A superfície declarada pode incluir serviços sem demanda atual.
- [ ] **BT-053** `infra.access` · Conferir SSH, permissões de arquivos e diretórios, serviços desnecessários e firewall. Contas administrativas podem modificar componentes críticos do host.
- [ ] **BT-054** `infra.container` · Revisar usuário, capacidades, volumes, privilégios e isolamento. Uma capacidade de kernel excessiva reduz o isolamento.
- [ ] **BT-055** `infra.tls` · Examinar certificados SSL/TLS, validade, nome e parâmetros do servidor. Certificados incorretos prejudicam a identificação do serviço.
- [ ] **BT-056** `infra.operations` · Conferir restaurações, monitoramento, retenção de logs e alertas. Sem restauração demonstrada, a disponibilidade das cópias é incerta.
- [ ] **BT-057** `cloud.iam` · Revisar privilégios efetivos e separação por ambiente. Políticas herdadas podem conceder acesso a outro ambiente.
- [ ] **BT-058** `cloud.storage` · Conferir acesso público, permissões e criptografia. Um objeto pode herdar exposição do bucket que o contém.
- [ ] **BT-059** `cloud.orchestration` · Revisar identidade de workloads, rede, permissões, CI/CD e secrets. Uma alteração declarativa pode afetar vários workloads de uma vez.

## Negócio e privacidade

- [ ] **BT-060** `business.price` · Comparar preço, cupom e desconto com fontes autorizadas. Descontos inconsistentes alteram a receita de cada pedido.
- [ ] **BT-061** `business.subscription` · Comparar plano, usuário, acesso a recursos e transições permitidas. Mudanças de plano podem desbloquear recursos pagos indevidamente.
- [ ] **BT-062** `business.balance` · Revisar invariantes e conciliação de lançamentos. Créditos inconsistentes afetam o saldo disponível ao cliente.
- [ ] **BT-063** `business.payment` · Verificar confirmação no backend, assinatura e etapas de aprovação. Um evento não confirmado pode provocar entrega indevida.
- [ ] **BT-064** `business.limit` · Verificar franquias, idempotência e duplicidade em reprocessamentos. Repetição de intenção pode consumir franquia ou saldo em dobro.
- [ ] **BT-065** `privacy.exposure` · Conferir necessidade de dados, CPF, cadastro, logs e perfis autorizados. Cada campo adicional amplia o impacto de uma exposição.
- [ ] **BT-066** `privacy.export` · Conferir escopo de consulta, campos e trilha de exportação. Exportações concentram direitos de leitura em um único arquivo.
- [ ] **BT-067** `privacy.retention` · Comparar ciclos de vida, trânsito, repouso, cópias e auditoria de acesso. Dados retidos além do necessário aumentam a exposição acumulada.

## Mobile, IoT e IA

- [ ] **BT-068** `mobile.storage` · Conferir armazenamento local, tokens e cópias do aplicativo. O dispositivo pode manter cópias após o encerramento da sessão.
- [ ] **BT-069** `mobile.permissions` · Revisar permissões de plataforma e transporte seguro. Uma permissão ampla expõe outros dados do aparelho.
- [ ] **BT-070** `iot.firmware` · Revisar política de atualização, assinatura e credenciais padrão. Uma atualização define a confiança no software do dispositivo.
- [ ] **BT-071** `iot.services` · Conferir serviços, isolamento, suporte e configuração de rede. Serviços legados podem persistir além do suporte do fabricante.
- [ ] **BT-072** `ai.context` · Comparar instruções, conteúdo recuperado, limites de contexto e memória. Uma instrução recuperada pode contradizer o objetivo do operador.
- [ ] **BT-073** `ai.rag` · Revisar filtros por usuário ou organização na recuperação, cache e resposta. Uma resposta pode incorporar documentos de outro cliente.
- [ ] **BT-074** `ai.agency` · Conferir permissões de ferramentas, validação de argumentos e aprovações. O alcance do agente depende das permissões efetivas das ferramentas.
- [ ] **BT-075** `ai.output` · Conferir tratamento da resposta antes de exibir ou consumir. Um consumidor automático pode tratar texto gerado como instrução.

## Contratos e cobertura avançada

- [ ] **BT-076** `web.framing` · Comparar políticas de enquadramento e normalização declaradas no proxy e na origem. O proxy e a origem precisam concordar sobre os limites da mensagem.
- [ ] **BT-077** `web.cache` · Conferir dimensão de identidade, origem confiável e cacheabilidade da resposta. Conteúdo privado pode ser reutilizado por uma resposta compartilhada.
- [ ] **BT-078** `injection.prototype` · Examinar o contrato de objetos e as chaves admitidas em mesclas. Propriedades herdadas podem mudar opções de segurança.
- [ ] **BT-079** `web.upload` · Revisar limites, tipo real, nome gerado, armazenamento privado e autorização de download. Um objeto enviado pode ser processado por vários consumidores.
- [ ] **BT-080** `api.graphql` · Comparar política de campos e resolvers com limites de complexidade. A autorização de um resolver pode divergir da rota principal.
- [ ] **BT-081** `api.websocket` · Revisar origem, sessão, expiração e autorização das mensagens por canal. Conexões duradouras podem sobreviver à revogação de acesso.
- [ ] **BT-082** `auth.federation` · Conferir emissor, destinatário, redirecionamento, estado, validade e biblioteca de verificação. Uma asserção só deve valer para o destinatário previsto.
- [ ] **BT-083** `secrets.keys` · Revisar uso de bibliotecas padronizadas, custódia, ciclo de vida e rotação. O uso de uma chave fora do seu contexto amplia o impacto de perda.
- [ ] **BT-084** `cloud.metadata` · Conferir identidade de workload e política de acesso a metadados da instância. A identidade da instância pode representar outros recursos.
- [ ] **BT-085** `api.context` · Comparar identidade em request, serviço, fila e armazenamento. Uma etapa intermediária pode perder a fronteira entre clientes.
- [ ] **BT-086** `auth.recovery` · Conferir recuperação, mudança de fator e notificações de sessão. Trocar o fator de acesso altera quem controla a conta.

## Segurança organizacional

- [ ] **BT-087** `iam.mfa` · Confrontar exigência de MFA e extrato de cobertura por função. Uma política escrita pode ter cobertura operacional parcial.
- [ ] **BT-088** `iam.review` · Confrontar proprietários, desligamentos, revisões e expiração de direitos. Uma conta inativa pode manter direitos de uma função antiga.
- [ ] **BT-089** `iam.external` · Conferir acesso de suporte, validade e revogação. Parceiros podem conservar acesso após o término do contrato.
- [ ] **BT-090** `pam.admin` · Comparar permissão administrativa efetiva com atividade e justificativa. Privilégios permanentes ampliam o alcance de erros operacionais.
- [ ] **BT-091** `pam.service` · Comparar função, escopo e segregação de responsabilidades. Serviços sem responsável acumulam direitos antigos.
- [ ] **BT-092** `insider.shared` · Verificar individualização, contas compartilhadas e trilhas de responsabilização. O uso compartilhado dificulta a atribuição de decisões.
- [ ] **BT-093** `insider.separation` · Revisar conflitos entre aprovação, execução e exportação de dados. Um único operador pode concentrar etapas incompatíveis.
- [ ] **BT-094** `governance.data` · Confrontar catálogo, retenção e controles de exportação. A classificação orienta acesso, finalidade e descarte.
- [ ] **BT-095** `infrastructure.environments` · Reconciliar baseline, segregação e exceções de ambiente. Uma exceção temporária pode virar configuração permanente.
- [ ] **BT-096** `logging.queries` · Conferir amostra sanitizada de consultas administrativas. Consultas sensíveis precisam ser atribuídas e justificadas.
- [ ] **BT-097** `logging.changes` · Verificar trilha de atualização, revisão e atribuição. Uma investigação precisa identificar a origem de cada mudança.
- [ ] **BT-098** `logging.alerts` · Revisar gatilhos, responsável, correlação e exemplos sintéticos de alertas. Um alerta sem responsável pode passar despercebido.

## Governança e continuidade

- [ ] **BT-099** `incident.response` · Conferir plano, exercícios e registros de resposta e escalonamento. Planos de resposta precisam funcionar durante uma interrupção.
- [ ] **BT-100** `vendor.access` · Comparar concessão, contrato e escopo técnico do parceiro. O contrato delimita a necessidade de acesso do fornecedor.
- [ ] **BT-101** `vendor.review` · Comparar datas de contrato, revisão, término e revogação. O trabalho do parceiro pode mudar antes do fim do contrato.
- [ ] **BT-102** `changes.approval` · Confrontar alterações, aprovação e plano de reversão. Alterações sem revisão dificultam a reversão de incidentes.
- [ ] **BT-103** `recovery.restore` · Reconciliar política de backup e testes de restauração. Uma cópia criada com sucesso pode não ser restaurável.
- [ ] **BT-104** `compliance.policy` · Revisar vigência, controle mapeado e exceções por obrigação. Exceções vencidas enfraquecem a comprovação de conformidade.
- [ ] **BT-105** `supply.build` · Revisar proveniência, acesso de CI/CD e promoção de builds. A proveniência conecta o código revisado ao artefato entregue.
- [ ] **BT-106** `credentials.lifecycle` · Conferir dono, distribuição, rotação e revogação. Segredos órfãos podem sobreviver ao sistema que os utilizava.
- [ ] **BT-107** `inventory.owner` · Cruzar inventário de serviços, aplicações internas e responsáveis. Aplicações esquecidas não recebem correções regularmente.
- [ ] **BT-108** `continuity.plan` · Comparar dependências, processos críticos e exercícios de continuidade. Uma dependência secundária pode impedir a retomada do negócio.

## Arquitetura distribuída

- [ ] **BT-109** `global.regions` · Revisar monólito ou serviços, regiões, zonas, multi-cloud, trânsito e residência. Dados replicados podem atravessar limites de residência.
- [ ] **BT-110** `global.discovery` · Revisar DNS, CDN, service discovery, dependências externas e plano de DR. A recuperação pode desviar tráfego para outra infraestrutura.
- [ ] **BT-111** `balancing.proxy` · Conferir reverse proxy, TLS, IP encaminhado, headers confiáveis e identidade. A aplicação depende da autenticidade do contexto recebido.
- [ ] **BT-112** `balancing.failover` · Comparar políticas por nó, health checks, sessão sticky e troca de região. Um nó de contingência pode ter políticas diferentes.
- [ ] **BT-113** `transaction.idempotency` · Comparar chaves, commits parciais, repetição de cobrança e conciliação. A mesma intenção pode chegar mais de uma vez.
- [ ] **BT-114** `transaction.saga` · Revisar ACID, isolamento, two-phase commit, saga, compensação, inbox e outbox. Uma compensação incompleta deixa serviços em estados divergentes.
- [ ] **BT-115** `concurrency.race` · Comparar crédito ou estoque atômico, TOCTOU, lost updates e write skew. Duas decisões válidas isoladamente podem exceder o saldo conjunto.
- [ ] **BT-116** `concurrency.locks` · Revisar deadlock, ordem de locks, versões, autorização concorrente e expiração. Um bloqueio vencido pode deixar uma escrita antiga prosseguir.
- [ ] **BT-117** `events.duplicate` · Revisar replay, entregas duplicadas, ordem, retry, consumer e dead-letter queue. Mensagens podem ser entregues novamente sem erro do produtor.
- [ ] **BT-118** `events.policy` · Conferir produtores, consumidores, esquema, integridade e mensagens inválidas. A fila cruza limites entre identidades de serviço.
- [ ] **BT-119** `replication.lag` · Comparar primário, réplicas, retenção, backups e consistência eventual. Uma leitura atrasada pode ignorar uma revogação recente.
- [ ] **BT-120** `replication.cache` · Revisar invalidação, origem, contaminação, chave de tenant e revogação. Uma chave incompleta mistura respostas de usuários distintos.
- [ ] **BT-121** `microservices.identity` · Confrontar mTLS, JWT, expiração, audiência, mesh, identidade e autorização interna. A autenticação do gateway pode não alcançar o serviço final.
- [ ] **BT-122** `microservices.boundary` · Revisar exposição de API interna, distribuição de segredos, gateway e network policy. Uma rede privada pode conter serviços de confiança diferente.
- [ ] **BT-123** `resilience.retry` · Examinar timeouts, tempestades de retry, circuit breakers, falhas parciais e degradação. Repetições simultâneas podem ampliar uma falha parcial.
- [ ] **BT-124** `volume.queue` · Revisar backpressure, cotas distribuídas e saturação de filas. Uma fila sem limite compromete os demais clientes.
- [ ] **BT-125** `volume.resources` · Avaliar amplificação, pools, contenção, conexões e cache stampede em modelo. A exaustão de um pool pode afetar serviços vizinhos.
- [ ] **BT-126** `federation.revocation` · Comparar federação, propagação de privilégios, revogação e tokens entre regiões. Uma sessão pode continuar válida em outra região.

## Matriz de autorização por operação

- [ ] **BT-127** `auth.access` · Comparar criação, leitura, edição e remoção por papel. Direito de leitura não implica permissão de escrita.
- [ ] **BT-128** `auth.access` · Conferir a decisão quando o usuário não tem papel. Um perfil indefinido deve receber a política restritiva.
- [ ] **BT-129** `auth.access` · Revisar o resultado da combinação de dois papéis. Permissões compostas podem contrariar a segregação prevista.
- [ ] **BT-130** `auth.access` · Validar o encerramento de uma delegação temporária. A data final precisa produzir perda efetiva de acesso.
- [ ] **BT-131** `auth.access` · Verificar o papel efetivo após troca de equipe. A mudança não deve acumular direitos das duas equipes.
- [ ] **BT-132** `api.object` · Conferir acesso a recurso arquivado. O estado de arquivo pode mudar a autorização aplicável.
- [ ] **BT-133** `api.object` · Comparar política de anexos e do documento pai. Anexos podem conter mais dados que o documento.
- [ ] **BT-134** `api.object` · Conferir a autorização de uma operação em lote item por item. Um conjunto pode reunir objetos de proprietários diferentes.
- [ ] **BT-135** `api.object` · Verificar a decisão ao transferir a propriedade. A transferência redefine os direitos do proprietário anterior.
- [ ] **BT-136** `api.function` · Comparar a função de aprovar e a de executar uma ação. A separação impede autoaprovação indevida.
- [ ] **BT-137** `api.tenant` · Verificar usuário com vínculo em duas organizações. A escolha ativa precisa limitar os resultados.
- [ ] **BT-138** `api.tenant` · Conferir convites pendentes na matriz de acesso. Um convite não equivale a vínculo aceito.
- [ ] **BT-139** `api.tenant` · Revisar a revogação ao excluir um membro da organização. Recursos anteriores podem manter uma lista de acesso obsoleta.
- [ ] **BT-140** `api.fields` · Comparar campos de leitura e de edição. Um atributo visível pode ser imutável.
- [ ] **BT-141** `api.fields` · Checar detalhes de erro por perfil. Uma mensagem pode revelar o estado de um objeto restrito.
- [ ] **BT-142** `api.internal` · Conferir sessões de suporte com representação de usuário. A trilha precisa distinguir operador e titular.
- [ ] **BT-143** `api.internal` · Revisar autorização das operações de manutenção agendadas. Uma tarefa automática age fora da sessão do solicitante.
- [ ] **BT-144** `api.auth` · Conferir proteção de rotas de compatibilidade. Clientes antigos ainda podem usar versões anteriores.
- [ ] **BT-145** `api.auth` · Comparar identidades de usuários e serviços. Uma identidade de máquina não representa consentimento humano.
- [ ] **BT-146** `auth.admin` · Verificar renovação de sessão antes de ação privilegiada. Uma sessão antiga pode preceder a concessão do privilégio.

## Consistência entre camadas

- [ ] **BT-147** `api.context` · Comparar organização ativa no navegador e no gateway. O contexto visual pode divergir do contexto recebido.
- [ ] **BT-148** `api.context` · Conferir correspondência do principal entre gateway e API. A transformação da identidade pode perder restrições.
- [ ] **BT-149** `api.context` · Verificar tenant na passagem da API para o serviço. A camada intermediária precisa preservar a separação contratual.
- [ ] **BT-150** `api.context` · Confrontar organização do serviço e filtro da consulta. Um filtro omitido compromete o isolamento no banco.
- [ ] **BT-151** `api.context` · Comparar tenant do evento e do consumidor. Trabalhos assíncronos podem perder a sessão de origem.
- [ ] **BT-152** `api.context` · Conferir contexto entre índice de busca e autorização. Um índice pode devolver resultados já removidos do escopo.
- [ ] **BT-153** `api.context` · Verificar contexto de organização em relatórios periódicos. O relatório pode ser entregue depois da troca de time.
- [ ] **BT-154** `api.context` · Mapear responsabilidade pelo tenant em cada integração. Cada fronteira precisa de uma autoridade definida.
- [ ] **BT-155** `api.integration` · Comparar estados de erro no provedor e no cliente. Uma recusa externa não deve virar confirmação local.
- [ ] **BT-156** `api.integration` · Revisar tratamento de respostas parciais da integração. Campos ausentes podem alterar a decisão de negócio.
- [ ] **BT-157** `microservices.identity` · Comparar a identidade do chamador com a do beneficiário. Uma operação delegada envolve dois titulares de permissão.
- [ ] **BT-158** `microservices.identity` · Conferir audiência de cada token de serviço. Serviços diferentes têm finalidades distintas.
- [ ] **BT-159** `microservices.boundary` · Conferir a transição de rede pública para rede interna. A troca de rede não substitui verificação de identidade.
- [ ] **BT-160** `data.tenant` · Conferir RLS para o papel anônimo em tabelas privadas. Dados de usuário exigem uma fronteira antes da leitura.
- [ ] **BT-161** `data.tenant` · Comparar USING e WITH CHECK na política de atualização. A linha resultante pode pertencer a outra organização.
- [ ] **BT-162** `data.tenant` · Conferir o papel efetivo em funções com direitos do definidor. As permissões da função podem exceder as do usuário.
- [ ] **BT-163** `data.tenant` · Revisar política das views expostas ao cliente. Uma view pode executar com outro contexto de permissões.
- [ ] **BT-164** `data.access` · Separar o papel de migração do papel de runtime. A aplicação raramente precisa alterar o esquema.
- [ ] **BT-165** `data.access` · Validar a limpeza de contexto no pool de conexões. Uma conexão reutilizada pode conservar informações da sessão anterior.
- [ ] **BT-166** `data.audit` · Revisar atribuição de operações disparadas por trigger. Uma alteração indireta precisa de vínculo com a intenção original.

## Regras de negócio e integridade financeira

- [ ] **BT-167** `business.price` · Confirmar moeda e precisão do preço. Uma unidade monetária divergente altera a cobrança.
- [ ] **BT-168** `business.price` · Verificar arredondamento dos itens e do total. Diferenças pequenas podem se acumular em faturas.
- [ ] **BT-169** `business.price` · Checar validade do catálogo na confirmação do pedido. O preço cotado pode ter expirado.
- [ ] **BT-170** `business.price` · Revisar política de combinação de cupons. Descontos acumulados podem ultrapassar o teto acordado.
- [ ] **BT-171** `business.price` · Conferir tratamento de quantidade zero ou negativa. A quantidade inválida pode inverter o movimento financeiro.
- [ ] **BT-172** `business.price` · Validar teto do desconto de campanha. Uma promoção não deve produzir receita negativa.
- [ ] **BT-173** `business.subscription` · Conferir transição de plano durante o período de teste. O teste pode conceder direitos além do prazo.
- [ ] **BT-174** `business.subscription` · Avaliar encerramento de recursos após cancelamento. Uma assinatura cancelada deve respeitar a data final.
- [ ] **BT-175** `business.subscription` · Verificar vigência de assentos adicionais. Usuários extras afetam cobrança e escopo de acesso.
- [ ] **BT-176** `business.subscription` · Comparar privilégios antes e depois do downgrade. Uma redução de plano pode deixar recursos antigos ativos.
- [ ] **BT-177** `business.payment` · Comparar pedido, valor e moeda da confirmação. Uma confirmação precisa corresponder à compra.
- [ ] **BT-178** `business.payment` · Conferir separação de pagamentos simulados e reais. Ambientes distintos não devem compartilhar efeitos financeiros.
- [ ] **BT-179** `business.payment` · Revisar cancelamento simultâneo à confirmação. Duas mudanças válidas podem criar estado impossível.
- [ ] **BT-180** `business.payment` · Conferir transições de pedido já encerrado. Um estado terminal não deve aceitar efeitos incompatíveis.
- [ ] **BT-181** `business.balance` · Comparar reembolsos parciais acumulados com o pagamento. A soma dos estornos pode exceder a compra.
- [ ] **BT-182** `business.balance` · Conferir expiração de créditos promocionais. Créditos promocionais têm regras diferentes dos valores pagos.
- [ ] **BT-183** `business.balance` · Validar conciliação entre extrato e saldo atual. Uma divergência persistente compromete a integridade contábil.
- [ ] **BT-184** `business.balance` · Revisar reservas temporárias de saldo. Uma reserva expirada pode manter o saldo indisponível.
- [ ] **BT-185** `business.limit` · Conferir fuso e janela de reinício da cota. O consumidor pode receber duas franquias no mesmo período.
- [ ] **BT-186** `business.limit` · Verificar uso agregado de várias chaves da mesma conta. A cota precisa refletir a entidade faturada.

## Concorrência, transações e eventos

- [ ] **BT-187** `concurrency.race` · Comparar duas reservas sobre o último item fictício. Duas confirmações podem ultrapassar o estoque disponível.
- [ ] **BT-188** `concurrency.race` · Conferir a disputa pelo mesmo crédito em memória. O crédito não pode financiar dois consumos completos.
- [ ] **BT-189** `concurrency.race` · Verificar um cupom de uso único em duas intenções. A reserva precisa preservar a unicidade do desconto.
- [ ] **BT-190** `concurrency.race` · Comparar a versão do recurso na leitura e na gravação. Uma escrita antiga pode apagar uma atualização válida.
- [ ] **BT-191** `concurrency.race` · Conferir uma revogação entre validação e confirmação. A permissão pode perder validade durante a transação.
- [ ] **BT-192** `concurrency.locks` · Revisar ordem de aquisição de dois bloqueios. Ordem inconsistente pode produzir espera circular.
- [ ] **BT-193** `concurrency.locks` · Conferir tratamento de conflito de versão otimista. Uma retomada deve considerar o estado atualizado.
- [ ] **BT-194** `concurrency.locks` · Verificar conclusão de trabalho após expiração da concessão. Uma geração antiga não deve confirmar o trabalho novo.
- [ ] **BT-195** `concurrency.locks` · Comparar bloqueio por objeto e por operação. Operações diferentes podem disputar o mesmo recurso.
- [ ] **BT-196** `transaction.idempotency` · Conferir escopo da chave por organização. Chaves idênticas de clientes distintos não representam a mesma intenção.
- [ ] **BT-197** `transaction.idempotency` · Comparar conteúdo original e pedido repetido. Uma chave reaproveitada com dados distintos exige decisão explícita.
- [ ] **BT-198** `transaction.idempotency` · Conferir retenção da chave durante a janela de retry. Uma repetição tardia pode criar um segundo lançamento.
- [ ] **BT-199** `transaction.idempotency` · Revisar resultado de confirmação após timeout. A resposta perdida não implica que a operação falhou.
- [ ] **BT-200** `transaction.saga` · Verificar compensação de cada etapa concluída. Uma interrupção parcial exige desfazer apenas o efeito devido.
- [ ] **BT-201** `transaction.saga` · Conferir repetição da própria compensação. A reversão duplicada também altera o saldo.
- [ ] **BT-202** `transaction.saga` · Validar relação entre gravação e publicação na outbox. Um commit sem evento deixa serviços divergentes.
- [ ] **BT-203** `events.duplicate` · Revisar persistência de consumo antes do reconhecimento. Uma reinicialização pode perder a marca de processamento.
- [ ] **BT-204** `events.duplicate` · Conferir reprocessamento da fila de descarte. Uma mensagem antiga precisa preservar sua identidade.
- [ ] **BT-205** `events.duplicate` · Comparar versão do evento com a versão da entidade. A chegada fora de ordem não deve regredir o estado.
- [ ] **BT-206** `events.policy` · Revisar descarte de eventos incompatíveis com o schema. Um registro inválido não deve parar outros consumidores.

## Agentes de IA e memória

- [ ] **BT-207** `ai.agency` · Comparar ferramentas declaradas pelo agente com o catálogo permitido. Um agente deve receber apenas capacidades necessárias.
- [ ] **BT-208** `ai.agency` · Revisar o escopo de diretórios de cada ferramenta. Um caminho compartilhado pode alcançar outros projetos.
- [ ] **BT-209** `ai.agency` · Conferir o vínculo entre ação aprovada e argumentos finais. A mudança dos parâmetros altera o alcance da autorização.
- [ ] **BT-210** `ai.agency` · Validar a expiração da autorização do operador. Uma aprovação antiga pode não refletir a intenção atual.
- [ ] **BT-211** `ai.agency` · Conferir a reação a ferramenta indisponível. O agente precisa comunicar a lacuna sem ampliar privilégios.
- [ ] **BT-212** `ai.agency` · Revisar delegação de tarefas entre especialistas. Um Worker não pode conceder autoridade adicional a outro.
- [ ] **BT-213** `ai.agency` · Validar o limite de custo por chamada ao modelo. O custo depende também do tamanho da resposta.
- [ ] **BT-214** `ai.agency` · Conferir teto de chamadas por auditoria. Ciclos de planejamento não devem gerar gastos ilimitados.
- [ ] **BT-215** `ai.agency` · Comparar ação registrada e ação efetivamente autorizada. A trilha precisa demonstrar o efeito previsto pelo operador.
- [ ] **BT-216** `ai.agency` · Testar cancelamento antes da próxima ferramenta fictícia. O operador precisa recuperar o controle da execução.
- [ ] **BT-217** `ai.context` · Conferir a separação de instruções e dados de documentos. Texto importado pode parecer uma ordem do operador.
- [ ] **BT-218** `ai.context` · Revisar a origem de mensagens atribuídas ao sistema. O nível de autoridade depende da origem real.
- [ ] **BT-219** `ai.context` · Conferir conteúdo de erros enviado ao modelo. Uma exceção pode conter detalhes internos desnecessários.
- [ ] **BT-220** `ai.context` · Comparar o resumo de sessão com as restrições originais. A compactação pode omitir uma exclusão importante.
- [ ] **BT-221** `ai.rag` · Conferir filtro de organização antes da busca vetorial. A seleção inicial define quais documentos entram em contexto.
- [ ] **BT-222** `ai.rag` · Revalidar permissões antes de anexar a evidência recuperada. Uma permissão pode ter mudado desde a indexação.
- [ ] **BT-223** `ai.rag` · Verificar atribuição de fonte nas citações geradas. A revisão depende de material rastreável.
- [ ] **BT-224** `ai.rag` · Comparar autorização dos documentos e seus fragmentos derivados. Um fragmento mantém a sensibilidade do documento original.
- [ ] **BT-225** `ai.output` · Conferir schema de chamadas de função antes da execução. A resposta estruturada pode conter argumentos incompatíveis.
- [ ] **BT-226** `ai.output` · Revisar links gerados antes da renderização. Um link automático pode indicar um destino fora da política.

## Ciclo de identidade

- [ ] **BT-227** `auth.password` · Revisar parâmetros de migração de hashes antigos. A transição precisa proteger contas que ainda não foram migradas.
- [ ] **BT-228** `auth.password` · Conferir limites de comprimento da biblioteca de hashing. Truncamento silencioso pode tornar senhas diferentes equivalentes.
- [ ] **BT-229** `auth.rate` · Comparar limite de cadastro e de reenvio de códigos. As duas etapas compartilham custos de entrega.
- [ ] **BT-230** `auth.rate` · Revisar política de desbloqueio após excesso de tentativas. A proteção precisa permitir recuperação legítima.
- [ ] **BT-231** `auth.reset` · Comparar respostas para contas existentes e inexistentes. Mensagens diferentes podem revelar a presença de uma conta.
- [ ] **BT-232** `auth.reset` · Verificar destino das notificações de recuperação. O canal precisa pertencer ao titular validado.
- [ ] **BT-233** `auth.mfa` · Confirmar uso único de códigos de recuperação. Um código aceito precisa perder utilidade depois do uso.
- [ ] **BT-234** `auth.mfa` · Revisar concessão e duração de dispositivos confiáveis. A confiança antiga pode persistir após alteração de risco.
- [ ] **BT-235** `auth.token` · Conferir algoritmos aceitos na biblioteca de JWT. A verificação deve seguir a configuração do emissor.
- [ ] **BT-236** `auth.token` · Conferir tolerância a divergência de relógio. Uma tolerância ampla prolonga a aceitação de tokens expirados.
- [ ] **BT-237** `auth.session` · Comparar identificador antes e depois do login. A promoção de sessão exige uma nova identidade de sessão.
- [ ] **BT-238** `auth.session` · Verificar expiração por inatividade e por duração máxima. São limites distintos para sessões ociosas e contínuas.
- [ ] **BT-239** `auth.federation` · Conferir igualdade exata do retorno OAuth. O código precisa retornar ao cliente registrado.
- [ ] **BT-240** `auth.federation` · Validar a associação da resposta de login à sessão solicitante. A resposta precisa concluir a intenção correta.
- [ ] **BT-241** `auth.federation` · Verificar o destinatário e vigência da asserção SAML. Um documento válido pode ser destinado a outra aplicação.

## APIs, navegador e upload

- [ ] **BT-242** `api.payload` · Conferir campos inesperados no esquema de atualização. Uma propriedade extra pode alterar estado protegido.
- [ ] **BT-243** `api.payload` · Revisar limites de paginação do servidor. Uma página grande pode concentrar dados desnecessários.
- [ ] **BT-244** `api.payload` · Checar ambiguidade entre valor nulo e campo ausente. O significado muda em operações parciais.
- [ ] **BT-245** `api.cors` · Revisar validade do cache de preflight. Permissões antigas podem permanecer depois de uma mudança.
- [ ] **BT-246** `api.cors` · Conferir a lista de cabeçalhos expostos ao navegador. Cabeçalhos internos podem conter informações de diagnóstico.
- [ ] **BT-247** `api.webhook` · Conferir a origem dos bytes usados na verificação do evento. Transformações podem alterar o conteúdo coberto pela assinatura.
- [ ] **BT-248** `api.webhook` · Comparar o horário do evento com a janela de aceitação. Uma notificação atrasada pode representar estado ultrapassado.
- [ ] **BT-249** `api.webhook` · Validar o comportamento quando falta a chave de verificação. Uma configuração incompleta não deve liberar processamento.
- [ ] **BT-250** `api.graphql` · Conferir autorização em campos aninhados. Uma relação pode apontar para dados de outro domínio.
- [ ] **BT-251** `api.graphql` · Revisar escopo de cache dos carregadores de dados. O mesmo identificador pode existir em clientes distintos.
- [ ] **BT-252** `api.websocket` · Confirmar desligamento de canais após revogação. Uma assinatura antiga pode manter a entrega de eventos.
- [ ] **BT-253** `api.websocket` · Verificar proteção de tópicos por usuário e tenant. A autorização do handshake não define todos os canais.
- [ ] **BT-254** `web.upload` · Conferir nomes de armazenamento gerados pelo servidor. O nome original pode colidir com objetos existentes.
- [ ] **BT-255** `web.upload` · Verificar validade das URLs temporárias de download. Um link duradouro mantém acesso após o uso esperado.
- [ ] **BT-256** `web.upload` · Conferir tratamento de objetos em quarentena. Um arquivo pendente de validação não deve ficar disponível.
- [ ] **BT-257** `web.csrf` · Revisar a política de mudança de estado por método. Navegação comum não deve alterar registros privados.
- [ ] **BT-258** `web.cache` · Checar separação das variantes de idioma e perfil. A chave de cache precisa refletir os dados exibidos.
- [ ] **BT-259** `web.framing` · Conferir tratamento documentado de mensagens HTTP ambíguas. Camadas diferentes precisam recusar a mesma ambiguidade.
- [ ] **BT-260** `frontend.cookie` · Revisar domínio e caminho de cookies administrativos. O alcance determina quais serviços recebem a sessão.
- [ ] **BT-261** `frontend.csp` · Conferir o modo de aplicação efetiva da política. Um relatório de violação pode existir sem bloqueio ativo.
- [ ] **BT-262** `frontend.maps` · Comparar arquivos de diagnóstico com o manifesto de publicação. Uma publicação ampla pode incluir fontes internas.

## Segredos e cadeia de fornecimento

- [ ] **BT-263** `frontend.storage` · Separar chaves publicáveis e credenciais privilegiadas do Supabase. Os dois tipos conferem níveis diferentes de autoridade.
- [ ] **BT-264** `secrets.source` · Conferir exclusão de arquivos locais de ambiente do Git. Novos arquivos podem entrar por engano em um commit.
- [ ] **BT-265** `secrets.logs` · Verificar remoção de dados em erros de integração. Um provedor pode devolver campos da requisição original.
- [ ] **BT-266** `secrets.production` · Revisar permissões de leitura de variáveis de implantação. O painel pode ampliar acesso além do processo de serviço.
- [ ] **BT-267** `secrets.keys` · Conferir separação de chaves por finalidade. Finalidades distintas precisam de ciclos de vida independentes.
- [ ] **BT-268** `dependencies.integrity` · Conferir a identidade de pacotes sugeridos por IA. Um nome plausível pode não corresponder ao projeto esperado.
- [ ] **BT-269** `dependencies.integrity` · Revisar integridade SRI de recurso externo estático. O navegador precisa conferir a versão aprovada do recurso.
- [ ] **BT-270** `dependencies.versions` · Comparar suporte dos runtimes com a janela de manutenção. Um runtime encerrado pode deixar de receber correções.
- [ ] **BT-271** `supply.build` · Revisar referência de cada ação de CI por SHA. Uma tag móvel pode mudar o comportamento do build.
- [ ] **BT-272** `supply.build` · Conferir a identidade da imagem por digest. A referência precisa apontar ao artefato testado.
- [ ] **BT-273** `supply.build` · Revisar permissões de escrita do pipeline de pull requests. Contribuições externas não devem receber autoridade de publicação.
- [ ] **BT-274** `supply.build` · Comparar artefato assinado e revisão promovida. A assinatura precisa refletir o código efetivamente implantado.

## Cloud e DNS

- [ ] **BT-275** `infra.container` · Revisar gravação em volumes compartilhados. Um processo pode alterar artefatos usados por outro.
- [ ] **BT-276** `infra.container` · Conferir política de usuário não privilegiado. O usuário do processo limita o alcance de falhas.
- [ ] **BT-277** `cloud.orchestration` · Revisar associação de service accounts aos pods. A credencial padrão pode exceder a necessidade da aplicação.
- [ ] **BT-278** `cloud.orchestration` · Conferir segregação por namespace e políticas de rede. O nome do namespace sozinho não restringe comunicações.
- [ ] **BT-279** `cloud.metadata` · Revisar acesso a metadados por tipo de workload. Apenas serviços que dependem desses dados precisam alcançá-los.
- [ ] **BT-280** `cloud.storage` · Conferir expiração das versões antigas de objetos. Uma versão removida da interface pode continuar armazenada.
- [ ] **BT-281** `osint.inventory` · Reconciliar aliases DNS e serviços de hospedagem ativos. Um destino abandonado sinaliza risco de tomada de subdomínio.
- [ ] **BT-282** `osint.inventory` · Conferir escopo de curingas DNS com a equipe responsável. Nomes novos podem herdar exposição inesperada.
- [ ] **BT-283** `osint.inventory` · Comparar registros SPF e remetentes contratados. Um remetente antigo pode continuar autorizado.
- [ ] **BT-284** `osint.inventory` · Verificar seletores DKIM ativos e respectivos responsáveis. Seletores obsoletos dificultam a gestão da identidade de envio.
- [ ] **BT-285** `osint.inventory` · Conferir alinhamento DMARC e tratamento dos relatórios. O domínio precisa acompanhar falhas de autenticação de correio.

## Distribuição e recuperação

- [ ] **BT-286** `balancing.proxy` · Revisar a origem dos cabeçalhos encaminhados. A aplicação precisa reconhecer qual camada definiu cada valor.
- [ ] **BT-287** `balancing.failover` · Comparar decisão de acesso antes e depois de troca de nó. Uma rota de contingência pode usar política diferente.
- [ ] **BT-288** `balancing.failover` · Conferir a dependência de sessão afim no controle de login. A sessão precisa manter integridade quando a afinidade termina.
- [ ] **BT-289** `global.regions` · Comparar residência declarada com destino de replicação. Uma réplica secundária também armazena informações reguladas.
- [ ] **BT-290** `global.discovery` · Verificar registro e retirada de serviços após mudança. Um endereço antigo pode receber tráfego indevido.
- [ ] **BT-291** `resilience.retry` · Checar limites de repetição e espera gradual. Clientes simultâneos podem amplificar uma indisponibilidade.
- [ ] **BT-292** `resilience.retry` · Conferir a regra de abertura do circuito de uma dependência. O serviço precisa limitar a propagação da falha.
- [ ] **BT-293** `volume.queue` · Verificar reserva de capacidade por organização. Um cliente não deve monopolizar a fila compartilhada.
- [ ] **BT-294** `volume.resources` · Revisar isolamento do pool de operações críticas. Relatórios pesados podem impedir processamento essencial.
- [ ] **BT-295** `replication.cache` · Comparar prazo de validade de cache e política de revogação. A autorização precisa refletir mudanças dentro do prazo acordado.
- [ ] **BT-296** `replication.lag` · Conferir se a leitura de decisão crítica requer dado atualizado. Uma réplica atrasada pode apresentar permissão removida.
- [ ] **BT-297** `federation.revocation` · Comparar horários de revogação em todas as regiões declaradas. A janela de propagação define o risco residual.
- [ ] **BT-298** `logging.alerts` · Revisar alertas de mudanças de privilégios fora da janela. Uma alteração relevante pode exigir confirmação independente.
- [ ] **BT-299** `recovery.restore` · Conferir integridade entre dados restaurados e fila de eventos. A recuperação não deve repetir operações já liquidadas.
- [ ] **BT-300** `continuity.plan` · Revisar procedimento de retorno à região principal. O retorno pode introduzir divergências após a contingência.
