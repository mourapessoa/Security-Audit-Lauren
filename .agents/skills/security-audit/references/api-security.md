# APIs, matriz de autorização e negócio

Modele cada rota como método, objeto, campos, ator, tenant e operação. A política esperada vem de especificação aprovada, a observação vem de uma fixture ou de relatório autorizado. Registre a proveniência das duas. Uma resposta correta em um método não comprova os demais.

Com `verify` em `api.object` forneça `roles` e `actions` com aliases, e dois mapas booleanos `policy` e `observed` indexados por `papel/ação/escopo`. Os escopos são `owner`, `same-tenant` e `other-tenant`. Cada célula ausente fica em `missing`. A demonstração em `tests/lab.py` usa uma tabela SQLite fictícia. Em `api.context`, use `trace_id`, `tenant`, `allowed` e `layers` com `frontend`, `gateway`, `api`, `service` e `database`. Cada camada tem os mesmos três campos. Traces distintos indicam lacuna.

Para `business` compare `unit_price`, `units`, `discount`, `charged`, `refund`, `balance` e `debits` em unidades inteiras. `events` é uma lista de IDs de efeitos e `approvals` representa o exemplo de dupla aprovação. Adapte o contrato à regra acordada antes de concluir sobre outro domínio.

Relacione controles com o OWASP API Security Top 10 de 2023. API1–3 tratam objeto, autenticação e propriedades. API4–6 cobrem recursos, funções e fluxos sensíveis. API7–10 abrangem requisições a destinos externos, configuração, inventário e consumo de APIs. [OWASP API Security](https://owasp.org/API-Security/editions/2023/en/0x11-t10/)
