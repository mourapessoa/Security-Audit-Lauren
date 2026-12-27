# Organizational Security Intelligence

Esta frente é independente. Use `kind=organization` para as 15 categorias ou restrinja `checks` a controles do cliente. Para cada amostra, documente fonte, período, universo, exceções, responsável por função, permissões mínimas, segregação e trilha de revisão. Compare política, configuração implantada, execução registrada e teste de eficácia. Use aliases e fontes consentidas, como extratos sanitizados de IAM, inventários, planos de IaC, CI/CD, registros de incidentes e atas de restauração.

Informe `sample` e `control_state`. Uma política sozinha permite `DOCUMENTED`. Uma configuração verificada permite `IMPLEMENTED`. Ambas aguardam validação operacional. Para `OPERATIONAL` anexe registro de operação. Para `TESTED` anexe teste de controle. `INEFFECTIVE` e `ABSENT` exigem evidência positiva, por exemplo uma exportação de escopo completo verificada e comparada com a obrigação. Use `INSUFFICIENT_EVIDENCE` e peça o documento ou a amostra que falta. “Não aplicável” exige justificativa.

Avalie funções e controles. Nunca infira intenção de pessoas. Não acesse mensagens ou contas, não revogue acessos nem aplique mudanças de política. A revisão técnica de dados pessoais é orientada pelo [guia de privacidade](lgpd-security.md).


## Acesso e risco interno

| Controle | Teste | Procedimento estático ou sintético | Resultado esperado |
| --- | --- | --- | --- |
| `iam.mfa` | Identity & Access Management | Confrontar exigência de MFA e extrato de cobertura por função. | Os perfis sujeitos ao requisito têm cobertura demonstrada. |
| `iam.review` | Revisão e desligamento | Confrontar proprietários, desligamentos, revisões e expiração de direitos. | Acessos expirados ou sem dono são tratados no prazo. |
| `iam.external` | Identidades de terceiros | Conferir acesso de suporte, validade e revogação. | Contas têm patrocinador e prazo. |
| `pam.admin` | Privileged Access Management | Comparar permissão administrativa efetiva com atividade e justificativa. | A administração é individual, mínima e rastreada. |
| `pam.service` | Contas de serviço | Comparar função, escopo e segregação de responsabilidades. | Cada serviço usa uma identidade adequada. |
| `insider.shared` | Insider Threat & Internal Risk | Verificar individualização, contas compartilhadas e trilhas de responsabilização. | As operações são vinculáveis a uma função individual. |
| `insider.separation` | Segregação | Revisar conflitos entre aprovação, execução e exportação de dados. | Atividades incompatíveis exigem revisão independente. |

## Dados, operação e detecção

| Controle | Teste | Procedimento estático ou sintético | Resultado esperado |
| --- | --- | --- | --- |
| `governance.data` | Data Security & Data Governance | Confrontar catálogo, retenção e controles de exportação. | O ciclo de vida corresponde à sensibilidade e ao contrato. |
| `infrastructure.environments` | Infrastructure Governance | Reconciliar baseline, segregação e exceções de ambiente. | A infraestrutura tem donos e desvios acompanhados. |
| `logging.queries` | Logging & Monitoring | Conferir amostra sanitizada de consultas administrativas. | Consulta, horário, objeto e identidade são rastreáveis. |
| `logging.changes` | Alterações | Verificar trilha de atualização, revisão e atribuição. | Alterações cadastrais produzem eventos suficientes. |
| `logging.alerts` | Detecção | Revisar gatilhos, responsável, correlação e exemplos sintéticos de alertas. | Sinais relevantes chegam ao canal de tratamento. |
| `incident.response` | Incident Response | Conferir plano, exercícios e registros de resposta e escalonamento. | A equipe demonstrou detecção, contenção e comunicação. |
| `vendor.access` | Third-Party & Vendor Risk | Comparar concessão, contrato e escopo técnico do parceiro. | Os direitos atendem apenas ao serviço contratado. |
| `vendor.review` | Recertificação de terceiros | Comparar datas de contrato, revisão, término e revogação. | Os acessos têm revisão e revogação verificáveis. |

## Governança e continuidade

| Controle | Teste | Procedimento estático ou sintético | Resultado esperado |
| --- | --- | --- | --- |
| `changes.approval` | Change Management | Confrontar alterações, aprovação e plano de reversão. | Alterações críticas são atribuíveis, aprovadas e reversíveis. |
| `recovery.restore` | Backup & Disaster Recovery | Reconciliar política de backup e testes de restauração. | Há evidência recente de restauração íntegra. |
| `compliance.policy` | Security Policies & Compliance | Revisar vigência, controle mapeado e exceções por obrigação. | A organização sustenta cada afirmação com evidência atual. |
| `supply.build` | Supply Chain Security | Revisar proveniência, acesso de CI/CD e promoção de builds. | O artefato aprovado é identificável na implantação. |
| `credentials.lifecycle` | Secrets & Credential Governance | Conferir dono, distribuição, rotação e revogação. | Cada credencial possui ciclo de vida controlado. |
| `inventory.owner` | Asset Inventory & Ownership | Cruzar inventário de serviços, aplicações internas e responsáveis. | O inventário cobre ativos ativos e legados. |
| `continuity.plan` | Business Continuity | Comparar dependências, processos críticos e exercícios de continuidade. | A recuperação atende aos objetivos documentados. |
