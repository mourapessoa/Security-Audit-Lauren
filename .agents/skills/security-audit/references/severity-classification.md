# Risco, severidade e priorização

Registre impacto demonstrado e potencial, pré-condições, exposição, probabilidade, sensibilidade, controles compensatórios e confiança. Uma hipótese conserva a prioridade preliminar. Conte como confirmado somente o que tiver evidência verificada. O maior nível de risco confirmado em aberto orienta o resumo.

| Nível | Contexto | Referência CVSS 4.0 |
| --- | --- | --- |
| CRITICAL | Comprometimento significativo e amplo | 9,0 a 10,0 |
| HIGH | Impacto relevante sobre ativos ou negócio | 7,0 a 8,9 |
| MEDIUM | Impacto moderado ou condicionado | 4,0 a 6,9 |
| LOW | Impacto limitado | 0,1 a 3,9 |
| INFORMATIONAL | Melhoria de controle | Sem equivalência automática |

A nota zero em CVSS é None. Informe vetor, nota, versão e fonte quando aplicável. O motor verifica formato e métricas base. Confira o cálculo na [FIRST](https://www.first.org/cvss/v4.0/specification-document). Para deficiências organizacionais justifique a severidade pelo risco de negócio.

Para componentes, confira pacote exato, versão resolvida, distribuição, correções retroportadas, condição aplicável e ambiente. Mapeie a causa ao [CWE](https://cwe.mitre.org/), confirme o registro [CVE](https://www.cve.org/) e confronte [NVD](https://nvd.nist.gov/), [OSV](https://osv.dev/), [GitHub Advisories](https://github.com/advisories) e [CISA KEV](https://www.cisa.gov/known-exploited-vulnerabilities-catalog). Registre a data da consulta. Não envie manifestos privados para consulta externa.

Associe ações de governança, identificação, proteção, detecção, resposta e recuperação ao [NIST CSF 2.0](https://www.nist.gov/cyberframework). Use [MITRE ATT&CK](https://attack.mitre.org/) para classificar cobertura de detecção em documentação já disponível.
