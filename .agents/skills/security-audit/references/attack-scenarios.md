# Attack Scenario Intelligence

A frente de correlação reutiliza ativos, relações e evidências. Cada proposta representa uma questão sobre controles que atuam em conjunto. O campo `attack_path` contém condições defensivas com IDs de ativos, achados, testes e evidências. Não gera instruções operacionais de exploração.

| Categoria | Controles a combinar | Impacto a avaliar |
| --- | --- | --- |
| authorization | Objeto, função, tenant, acesso administrativo e projeção de dados | Alcance indevido de registros |
| backoffice | Painéis internos, contas privilegiadas, sistemas legados e trilhas | Alterações sem atribuição |
| accounts | Privilégios, contas compartilhadas, MFA, revisão e revogação | Perda de responsabilização |
| integrations | Fornecedor, API, token, suporte e webhook | Ampliação de direitos entre organizações |
| privacy | Cadastro, CPF, logs, exportação, acesso e retenção | Divulgação excessiva |
| detection | Consulta, alteração, correlação, alerta e responsável | Atraso para detectar e responder |
| distributed | Revogação, cache, réplica, falhas parciais, retries e eventos | Decisão desatualizada ou efeito duplicado |

O Planner recebe resultados revisados. Regras de coocorrência geram propostas `THEORETICAL` com confiança baixa para controles relacionados no mesmo ativo ou em vizinhos do grafo. A severidade preliminar usa a maior severidade individual. O revisor precisa justificar a probabilidade e o efeito adicional, considerando clientes, parceiros, integridade, finanças, continuidade, reputação e privacidade. Não some notas.

Use `scenarios` para a projeção atual e `history` com `kind=Scenario` para versões anteriores. Para enriquecer um cenário, envie `correlate` com `findings` (lista de pelo menos dois IDs), `title`, `description`, `entry_conditions`, `required_permissions`, `potential_impact`, `confidence`, `risk_level`, `category`, `recommendations`, `probability` e `validation_status`. A mesma combinação de IDs e categoria mantém identidade. Relacione novos achados pelo retorno de seus próprios testes. Para levantar uma questão adicional durante a avaliação, use o contrato de hipóteses do Planner.

- `EVIDENCED` exige vínculos observados e referência verificada para cada condição.
- `REPRODUCED` e `CONFIRMED` exigem ainda `combined_evidence`, uma prova independente de teste controlado com confiança alta e `observed_impact`. O operador atesta escopo e suficiência da prova. Reprodução de laboratório tem alcance restrito ao laboratório.
- Use `UNVALIDATED` quando faltar prova e `DISCARDED` após revisão desfavorável. Documente a razão. O cenário não soma outro achado. Se um componente for corrigido ou descartado, a consulta passa a sinalizar `UNVALIDATED` e `review_required`, preservando a confirmação histórica. Revise as condições do cenário original antes de afirmar risco residual.

## Lições públicas usadas como referência

Em 2021 o iFood atribuiu alterações cadastrais ao uso indevido de uma conta de prestador autorizada a editar os dados. Isso orienta a revisão de acesso de suporte e trilhas de alteração. [Comunicado reproduzido pelo NSC Total](https://www.nsctotal.com.br/cotidiano/ifood-hackeado-restaurantes-mudam-de-nome-no-app-e-usuarios-de-sc-ficam-preocupados)

O episódio de dezembro de 2025, noticiado em junho de 2026, motiva verificações de acesso a cadastros, minimização de campos e resposta a incidentes. Não extrapole a causa técnica a partir de notícias. Todos os exemplos da skill usam entidades fictícias. [Cobertura do Times Brasil](https://timesbrasil.com.br/empresas-e-negocios/ifood-expoe-milhoes-de-brasileiros-a-golpistas-e-omite-fato-das-autoridades-de-protecao-de-dados/)
