# Revisão de segurança

## Resumo para decisão

Registre objetivo, escopo autorizado, versão, ambiente, fontes, controles examinados, principais riscos em aberto e o que não pôde ser verificado.

## Registro por achado

| Campo | Conteúdo necessário |
| --- | --- |
| Identificação | ID, título, categoria, ativo e arquivo ou contrato com localização |
| Diagnóstico | Confirmado, plausível, inconclusivo, corrigido ou falso positivo |
| Severidade | CRITICAL, HIGH, MEDIUM, LOW ou INFORMATIONAL com justificativa e CVSS 4.0 quando aplicável |
| Evidência | Referência sanitizada, teste sintético, resultado esperado e observado |
| Impacto | Efeito comprovado na amostra e consequência potencial no negócio |
| Correção | Mudança mínima, responsável por função, aprovação e regressão |
| Reteste | Revisão inicial e posterior, resultado e pendências |

Ordene por risco confirmado e exponha as lacunas de evidência. Omita credenciais, identificação pessoal, corpos de requisição, cookies e logs brutos.
