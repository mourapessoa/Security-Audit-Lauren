# Dual Graph

O SQLite recebe eventos ordenados por `seq`. Cada evento possui `id` único, `audit`, `kind`, `asset`, `task`, `worker`, `parent`, `stamp` em UTC e `data`. Os campos de ligação sem aplicação ficam vazios. A raiz real do projeto determina o nome do banco dentro de `--state`. Use pastas privadas diferentes para projetos ou clientes distintos, inclusive quando reutilizar o mesmo caminho de checkout.

## Entidades e relações

| Entidade | Identidade e ligações |
| --- | --- |
| Audit | ID do operador dentro do projeto. O evento inicial guarda objetivo, autorização, arquitetura e limites. |
| Asset | Chave curta única na auditoria, tipo, identidade, fonte, confiança, arquivos e controles autorizados. |
| AssetRelationship | Aresta do ativo da tarefa para outro ativo do mesmo escopo. Relações `uses`, `hosts`, `depends-on`, `exposes` e `part-of`. |
| Exploration | Projeção cronológica de todos os eventos de um `audit`, incluindo hipóteses, interrupções e decisões. |
| Decision | Motivo e número de alternativas avaliadas. O pai pode ser o achado ou a solicitação de reteste. |
| Task e Worker | O ID do evento Task identifica a tarefa. O campo `worker` referencia o perfil. O pai é a decisão do Planner. |
| ToolExecution | Adaptador, resultado e argumentos permitidos. Eventos Gate registram a classe da operação. |
| Evidence e Observation | Fatos, contexto ou hipóteses ancorados em tarefa e ativo. Uma observação referencia evidências. |
| Finding | Achado com localização, classificação, evidências e recomendação. |
| Validation | Vínculo `parent` com o Finding anterior e referências à nova evidência. |
| Result, State e Report | Fechamento da tarefa, ciclo de vida da auditoria e fotografia dos relatórios. |

## Como consultar

Envie os filtros seguintes a `history`. São objetos JSON independentes.

| Consulta | Entrada |
| --- | --- |
| Trajetória de um ativo | `{"asset":"pedidos"}` |
| Atribuições do especialista | `{"kind":"Task","worker":"api"}` |
| Evidências, solicitações e validações de um achado | `{"finding":"ID_DO_ACHADO"}` |
| Todos os eventos produzidos por uma tarefa | `{"task":"ID_DA_TAREFA"}`. A tarefa em si é recuperada com `{"id":"ID_DA_TAREFA"}`. |
| Relações e decisões | `{"kind":"AssetRelationship"}` e `{"kind":"Decision"}` |
| Tráfego minimizado | `{"kind":"Evidence","task":"ID_DA_TAREFA"}`. Agrupe por `http.pair` na tarefa. |
| Histórico completo | `{}` |

Um serviço e sua versão podem ser ativos distintos ou observações do mesmo ativo. Registre portas com serviço e protocolo na identidade, e endpoints com método e rota parametrizada. Canonicalize nomes DNS, IPs e aliases antes do registro. Uma mudança de versão gera uma nova observação. Relações repetidas no tempo são evidência histórica, consolide por origem, relação e destino ao visualizar.

Ao usar `compare` com `{"previous":"revisao-1"}`, o motor exige o mesmo projeto e o mesmo conjunto de chaves, identidades, tipos, arquivos e controles. Para reutilizar conhecimento com autorização, indique `"reuse":"revisao-1"` em uma nova inicialização. Os resumos entram como hipóteses com proveniência, sem transferir aprovações nem resultados definitivos. Proteja o SQLite como informação interna e observe o período de retenção combinado.
