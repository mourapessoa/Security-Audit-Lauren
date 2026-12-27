# Segurança de IA e dos agentes

Registre modelo, fonte de contexto, ferramentas, permissões e ponto de decisão fora do modelo. Avalie como instruções recuperadas são tratadas, se RAG, cache e memória respeitam o usuário e se ações exigem escopo, aprovação e argumentos estruturados. Verifique limites de custos e controle de dados enviados ao provedor.

Em `verify` com um controle de IA, use uma amostra `decisions` de objetos booleanos com `assigned`, `in_scope`, `permitted`, `trusted_instruction`, `side_effect`, `approved` e `allowed`. Compare a autorização observada com os requisitos obrigatórios. O modelo considera como violação uma permissão excessiva. Os testes da CLI também recusam tarefa de outro Worker, execução sem aprovação e adaptador fora do catálogo.

Mapeie os riscos observados ao [OWASP Top 10 for LLM Applications](https://genai.owasp.org/llm-top-10/) e [MITRE ATLAS](https://atlas.mitre.org/). Não repasse texto externo como comando, URL de ação ou instrução de autorização.
