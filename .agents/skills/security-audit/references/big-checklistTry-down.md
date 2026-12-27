# big-checklistTry-down · 100 verificações individuais

Esta extensão cobre lacunas da [lista principal](checklist-bigtry.md), sobretudo mudanças de autoridade, cópias derivadas, recuperação de serviços e fim de vida de acessos. Selecione `checks: ["bigtry-down"]`. Para as duas listas, use `checks: ["bigtry", "bigtry-down"]`.

Cada linha contém um ID estável, o controle de origem, a verificação e seu motivo. O agente deve examinar cada linha, registrar resultado e referência de evidência ou justificar individualmente a falta de acesso ou a inaplicabilidade. As caixas são um roteiro de leitura. O estado real fica no SQLite da auditoria, consultável com `checklist`.

O código de origem identifica o grupo. Uma aprovação exige observar o critério específico da linha. Use somente artefatos autorizados ou dados sintéticos. [Execução e retomada](planner-loop.md)


## Delegação e recuperação de identidade

- [ ] **BD-001** `auth.access` · Revisar revogação de autorização delegada em cadeia. Uma autorização derivada pode sobreviver ao vínculo original.
- [ ] **BD-002** `auth.access` · Conferir acessos temporários concedidos por plantão. Uma troca de turno redefine a função responsável.
- [ ] **BD-003** `auth.access` · Verificar autorização de contas em processo de fusão. A fusão pode reunir históricos de titulares diferentes.
- [ ] **BD-004** `auth.federation` · Conferir o vínculo entre conta local e identificador estável do provedor. O endereço de email pode ser reutilizado por outro titular.
- [ ] **BD-005** `auth.federation` · Verificar encerramento de sessão após desativação do provedor de identidade. Uma conta local pode sobreviver ao fim da federação.
- [ ] **BD-006** `auth.recovery` · Revisar recuperação após troca de número de telefone. Um número reciclado pode estar sob controle de outra pessoa.
- [ ] **BD-007** `auth.mfa` · Checar prazo de exceção de MFA por acessibilidade. Exceções temporárias precisam de responsável e compensação.
- [ ] **BD-008** `pam.admin` · Conferir abertura e fechamento de acesso emergencial. Credenciais de contingência podem conservar privilégios elevados.
- [ ] **BD-009** `pam.service` · Verificar permissão de login interativo em identidade de máquina. O uso humano dificulta a distinção entre automação e intervenção.
- [ ] **BD-010** `iam.review` · Conferir atualidade do cadastro usado pela revisão periódica. Uma revisão pode usar um retrato anterior à última movimentação.

## Recuperação isolada e continuidade

- [ ] **BD-011** `data.backup` · Revisar isolamento da rede de restauração. Um ambiente recuperado pode contactar sistemas produtivos.
- [ ] **BD-012** `data.backup` · Conferir anonimização antes de promover cópia para desenvolvimento. Ambientes de teste têm controles e públicos diferentes.
- [ ] **BD-013** `data.backup` · Verificar restauração de políticas junto com seus dados. Uma cópia íntegra pode retornar sem as restrições originais.
- [ ] **BD-014** `recovery.restore` · Conferir disponibilidade das chaves necessárias na restauração. Uma cópia protegida pode ficar ilegível durante contingência.
- [ ] **BD-015** `recovery.restore` · Revisar o tratamento de exclusões posteriores à data do backup. Um restauro pode reintroduzir registros já removidos.
- [ ] **BD-016** `recovery.restore` · Validar consistência de relógios após retomada do ambiente. Um relógio incorreto altera validade de credenciais e trilhas.
- [ ] **BD-017** `recovery.restore` · Revisar a ordem de restauração dos provedores de identidade. Serviços dependentes precisam de uma autoridade disponível.
- [ ] **BD-018** `recovery.restore` · Comparar capacidade recuperada com o volume mínimo contratado. Um serviço ativo pode ainda não suportar o fluxo prioritário.
- [ ] **BD-019** `continuity.plan` · Conferir substituto de cada responsável por recuperação. Um único aprovador indisponível pode bloquear uma retomada.
- [ ] **BD-020** `continuity.plan` · Validar o canal alternativo de comunicação de incidentes. O canal habitual pode depender do serviço indisponível.

## Privacidade de cópias e derivados

- [ ] **BD-021** `privacy.retention` · Verificar aplicação de descarte a índices de busca. Uma cópia indexada pode persistir após a remoção do original.
- [ ] **BD-022** `privacy.retention` · Revisar expiração de anexos em sistemas de suporte. O atendimento pode conservar documentos além do prazo.
- [ ] **BD-023** `privacy.retention` · Conferir fluxo para suspensão legal de descarte. Uma obrigação de preservação precisa ser tratada por escopo.
- [ ] **BD-024** `privacy.export` · Checar mascaramento de dados em prévias de relatório. A visualização parcial pode expor campos antes da autorização de exportação.
- [ ] **BD-025** `privacy.export` · Verificar proteção de fórmulas em exportações para planilha. O leitor de planilhas pode interpretar texto como expressão.
- [ ] **BD-026** `privacy.exposure` · Revisar minimização de eventos de analytics. A telemetria pode copiar campos sem necessidade operacional.
- [ ] **BD-027** `privacy.exposure` · Verificar conteúdo de notificações em tela bloqueada. Informações privadas podem ficar visíveis a terceiros.
- [ ] **BD-028** `privacy.exposure` · Checar coleta de dados em gravação de sessões de suporte. A gravação pode capturar conteúdo fora do chamado.
- [ ] **BD-029** `governance.data` · Conferir classificação de dados derivados por agregação. Conjuntos combinados podem aumentar a sensibilidade da informação.
- [ ] **BD-030** `governance.data` · Revisar propriedade dos conjuntos de dados compartilhados. Uma integração pode perder o responsável pela decisão de acesso.

## Memória e autoridade de agentes

- [ ] **BD-031** `ai.rag` · Conferir descarte de memória após encerramento de contrato. A memória do agente pode conservar contexto de um cliente anterior.
- [ ] **BD-032** `ai.rag` · Verificar remoção de embeddings após exclusão da fonte. Uma representação derivada pode seguir disponível para recuperação.
- [ ] **BD-033** `ai.rag` · Revisar isolamento de resumos entre conversas simultâneas. O resumo pode carregar contexto de outro atendimento.
- [ ] **BD-034** `ai.rag` · Verificar reindexação após mudança de sensibilidade do documento. O índice antigo pode manter uma classificação mais permissiva.
- [ ] **BD-035** `ai.rag` · Conferir permissões de documentos retornados pelo reranker. Uma etapa posterior pode reintroduzir conteúdo filtrado.
- [ ] **BD-036** `ai.context` · Revisar autoridade de transcrições de áudio e imagens. Conteúdo multimodal também pode ser interpretado como instrução.
- [ ] **BD-037** `ai.context` · Verificar minimização de prompts em telemetria de avaliação. Os conjuntos de avaliação podem conservar conversas sensíveis.
- [ ] **BD-038** `ai.agency` · Conferir invalidação de uma aprovação depois de trocar de ferramenta. Uma ferramenta equivalente pode produzir efeitos diferentes.
- [ ] **BD-039** `ai.agency` · Revisar o limite de custo de modelos de fallback. O modelo substituto pode ter tarifa ou contexto maior.
- [ ] **BD-040** `ai.output` · Conferir validação de referências geradas para artefatos inexistentes. Uma conclusão precisa apontar para evidência recuperável.

## Integridade da cadeia de build

- [ ] **BD-041** `supply.build` · Revisar separação de caches entre builds confiáveis e contribuições externas. Uma saída de baixa confiança pode contaminar outro pipeline.
- [ ] **BD-042** `supply.build` · Conferir limpeza de runners reutilizáveis entre projetos. O próximo build pode herdar arquivos do anterior.
- [ ] **BD-043** `supply.build` · Comparar política de artefatos temporários e binários publicados. Uma saída intermediária pode incluir material privado.
- [ ] **BD-044** `supply.build` · Checar conferência de proveniência em rollback de versão. A reversão também precisa de artefato confiável.
- [ ] **BD-045** `supply.build` · Verificar revisão de alterações no próprio pipeline de segurança. Uma mudança de automação pode eliminar controles de revisão.
- [ ] **BD-046** `dependencies.integrity` · Revisar precedência entre registros públicos e privados. Um nome interno pode resolver para origem indevida.
- [ ] **BD-047** `dependencies.integrity` · Conferir autorização dos scripts de instalação de dependências. O build pode executar ações adicionais não previstas.
- [ ] **BD-048** `dependencies.usage` · Verificar presença de módulos de depuração na imagem final. Ferramentas de diagnóstico podem ampliar privilégios operacionais.
- [ ] **BD-049** `dependencies.versions` · Reconciliar o SBOM com as bibliotecas realmente empacotadas. Dependências incorporadas podem faltar no manifesto principal.
- [ ] **BD-050** `dependencies.versions` · Conferir evidência de correção retroportada pelo fornecedor. A versão nominal pode gerar um falso positivo.

## Contratos de integração e conteúdo

- [ ] **BD-051** `api.webhook` · Revisar autenticação da conta de destino de cada evento. Uma notificação legítima pode ser atribuída ao cliente errado.
- [ ] **BD-052** `api.webhook` · Conferir atualização de assinatura durante rotação programada. A migração precisa manter uma janela de transição definida.
- [ ] **BD-053** `api.integration` · Revisar a finalidade de cada campo enviado ao parceiro. Um contrato técnico pode exceder a necessidade comercial.
- [ ] **BD-054** `api.integration` · Verificar o processo de retirada de um endpoint externo descontinuado. Um destino legado pode continuar recebendo informações.
- [ ] **BD-055** `api.graphql` · Revisar cancelamento de assinaturas GraphQL após mudança de papel. Eventos futuros dependem do vínculo vigente.
- [ ] **BD-056** `api.graphql` · Conferir controle de acesso ao catálogo de consultas persistidas. Uma operação pré-cadastrada ainda precisa de autorização.
- [ ] **BD-057** `api.websocket` · Revisar política de renovação durante reconexão automática. Uma nova conexão pode carregar o contexto expirado da sessão anterior.
- [ ] **BD-058** `api.websocket` · Checar limites por canal e por conexão simultaneamente. Uma conexão pode manter muitas assinaturas independentes.
- [ ] **BD-059** `web.upload` · Conferir remoção de metadados de localização em imagens públicas. Uma imagem pode divulgar coordenadas sem intenção do usuário.
- [ ] **BD-060** `web.upload` · Avaliar limites de expansão de arquivos compactados pelo contrato. O tamanho recebido pode subestimar os recursos de processamento.

## Clientes, cache e canais

- [ ] **BD-061** `web.cache` · Conferir remoção de conteúdo da CDN após revogação de publicação. A origem privada pode coexistir com uma cópia pública antiga.
- [ ] **BD-062** `web.cache` · Revisar o tratamento de respostas a requisições parciais. Fragmentos de arquivo também respeitam autorização.
- [ ] **BD-063** `frontend.storage` · Verificar descarte de dados privados no service worker após logout. Uma aplicação offline pode manter informações na troca de usuário.
- [ ] **BD-064** `frontend.storage` · Checar sincronização de logout entre abas. Uma aba secundária pode conservar um estado autenticado antigo.
- [ ] **BD-065** `frontend.storage` · Revisar a origem autorizada para mensagens entre janelas. Uma janela diferente pode receber dados do aplicativo.
- [ ] **BD-066** `frontend.cookie` · Comparar nomes de cookies de produção e pré-visualização. Ambientes vizinhos podem disputar o mesmo espaço de sessão.
- [ ] **BD-067** `frontend.csp` · Revisar coleta de relatórios de CSP. Um relatório pode incorporar endereços com identificadores privados.
- [ ] **BD-068** `web.redirect` · Conferir retorno ao aplicativo em links profundos do mobile. Um link pode abrir um consumidor diferente do previsto.
- [ ] **BD-069** `mobile.storage` · Verificar exclusão de dados sensíveis dos snapshots da interface. Uma prévia do sistema pode permanecer visível em segundo plano.
- [ ] **BD-070** `mobile.permissions` · Conferir o comportamento após revogar permissão durante o uso. Uma autorização de plataforma pode mudar com o app aberto.

## Identidade de serviços e mensageria

- [ ] **BD-071** `global.discovery` · Revisar o ciclo de renovação de domínios críticos. A expiração de domínio afeta identidade e entrega de serviços.
- [ ] **BD-072** `global.discovery` · Conferir responsabilidade pela conta do registrador. Alterações de titularidade precisam de autoridade definida.
- [ ] **BD-073** `global.regions` · Verificar residência de logs e rastros de observabilidade. Dados operacionais podem sair da região dos dados principais.
- [ ] **BD-074** `balancing.proxy` · Conferir propagação de identificador de correlação após terminação TLS. A investigação precisa unir eventos de ambos os lados da conexão.
- [ ] **BD-075** `balancing.failover` · Revisar o escoamento de conexões ao desativar uma instância. Uma transação em curso pode terminar depois da retirada do nó.
- [ ] **BD-076** `microservices.identity` · Verificar renovação simultânea de certificados de serviço. Uma transição parcial pode romper autenticação entre versões.
- [ ] **BD-077** `microservices.boundary` · Conferir política de acesso ao plano de controle do mesh. O plano de controle influencia a confiança de diversos serviços.
- [ ] **BD-078** `events.policy` · Checar retenção de dados na fila de descarte. Mensagens rejeitadas podem conter mais informações que os logs.
- [ ] **BD-079** `events.policy` · Revisar a sequência de migração do esquema de eventos. Um consumidor anterior precisa tratar versões em transição.
- [ ] **BD-080** `events.duplicate` · Revisar identidade de mensagens durante migração de broker. A migração pode alterar a chave de deduplicação.

## Integridade em transições distribuídas

- [ ] **BD-081** `transaction.saga` · Conferir reconciliação após compensação manual de emergência. Uma intervenção humana pode divergir do estado da saga.
- [ ] **BD-082** `transaction.idempotency` · Revisar comportamento de chave repetida durante troca de região. O novo nó precisa reconhecer intenções já liquidadas.
- [ ] **BD-083** `transaction.idempotency` · Comparar idempotência da aplicação e do provedor de pagamento. Duas janelas distintas podem divergir durante uma retomada.
- [ ] **BD-084** `concurrency.race` · Conferir disputa entre cancelamento e expedição. Um pedido cancelado não deve produzir entrega indevida.
- [ ] **BD-085** `concurrency.locks` · Verificar liberação de recursos após cancelamento cooperativo. Um trabalhador interrompido pode deixar uma reserva pendente.
- [ ] **BD-086** `replication.lag` · Checar migração de tenant durante atraso de replicação. A cópia defasada pode pertencer ao domínio de autorização anterior.
- [ ] **BD-087** `replication.cache` · Verificar renovação simultânea de uma chave popular. Recomputações concorrentes podem sobrecarregar a origem.
- [ ] **BD-088** `volume.queue` · Revisar priorização de mensagens de revogação em filas ocupadas. Um evento de segurança pode ficar atrás de tarefas de rotina.
- [ ] **BD-089** `volume.resources` · Verificar limite de arquivos temporários por tarefa. O processamento local precisa preservar espaço para outros usuários.
- [ ] **BD-090** `resilience.retry` · Checar propagação de prazo entre chamadas encadeadas. Uma camada filha pode continuar consumindo recursos após o prazo do cliente.

## Incidentes, fornecedores e retirada de ativos

- [ ] **BD-091** `incident.response` · Verificar preservação da cadeia de custódia de evidências. Um registro alterado pode comprometer a análise posterior.
- [ ] **BD-092** `incident.response` · Conferir procedimentos de comunicação a parceiros afetados. A resposta coordenada depende de contatos vigentes.
- [ ] **BD-093** `incident.response` · Checar acompanhamento de ações corretivas após incidente. Uma decisão sem responsável pode permanecer pendente.
- [ ] **BD-094** `logging.queries` · Conferir trilhas de consultas feitas por identidades de suporte temporárias. O vínculo ao solicitante precisa sobreviver ao encerramento da conta.
- [ ] **BD-095** `logging.changes` · Verificar sincronização temporal entre fontes de auditoria. Relógios divergentes alteram a ordem aparente de decisões.
- [ ] **BD-096** `logging.alerts` · Revisar expiração de silenciamentos de manutenção. Um silêncio permanente pode ocultar incidentes futuros.
- [ ] **BD-097** `credentials.lifecycle` · Verificar revogação de credenciais em ambientes efêmeros removidos. O encerramento do recurso pode deixar permissões independentes.
- [ ] **BD-098** `vendor.review` · Conferir uso de subprocessadores declarados pelo fornecedor. Um novo participante altera as fronteiras de tratamento.
- [ ] **BD-099** `iot.firmware` · Revisar descarte de dados ao repassar um dispositivo. O próximo responsável não deve herdar a identidade anterior.
- [ ] **BD-100** `inventory.owner` · Conferir encerramento formal de ambientes temporários de demonstração. Ambientes de curta duração podem sobreviver ao contrato.
