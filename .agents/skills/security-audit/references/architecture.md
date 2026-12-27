# Arquitetura do Security Intelligence Engine

Use esta referência para adaptar a skill a outro ambiente de desenvolvimento. O [modo Go](go-only.md) distribui um executável independente com estado JSON e relatórios estruturados. Os dois modos usam o [contrato comum](runtime.json) e os mesmos controles, com um supervisor e um Planner por auditoria. O modo Python exige Python 3.10+, SQLite incluído na biblioteca padrão, um sistema POSIX e uma pasta privada autorizada. A implementação de referência é Linux. O revisor pode ser uma pessoa ou um modelo no ambiente do operador.

## Fronteiras entre camadas

| Camada | Entrada e responsabilidade | Saída |
| --- | --- | --- |
| Intelligence Engine | [engine.py](../scripts/engine.py) recebe uma operação e abre uma transação por mensagem. | JSON ou relatório Markdown. |
| Planner | [planner.py](../scripts/planner.py) cruza ativos, resultados e limites. | Decisão justificada e até uma tarefa. |
| Dual Graph | [memory.py](../scripts/memory.py) persiste eventos e verifica integridade das evidências. | Projeções históricas por auditoria. |
| Workers | [workers.py](../scripts/workers.py) associa domínio, perfil de revisão e adaptadores permitidos. | Instruções e retorno estruturado sob supervisão. |
| Evidence | [evidence.py](../scripts/evidence.py) confere a conclusão e os vínculos. | Evidência, observação, achado, validação e resultado. |
| Tool Adapters | [adapters.py](../scripts/adapters.py) copia arquivos autorizados para uma área privada e isola processos. | Estado, comando fixo e sinal de triagem. |
| LLM Providers | [providers.py](../scripts/providers.py) monta o pacote e valida o envelope de resposta. | Contrato JSON versionado independente do modelo. |
| State Machine | [state_machine.py](../scripts/state_machine.py) confere estado, Worker, tarefa e classe da operação. | Transições e registro das decisões de aprovação. |
| Observability | [observability.py](../scripts/observability.py) projeta controles, riscos e custos reservados. | Métricas e relatórios. |

## Fluxo automático no Go

`automatic.go` coordena `discovery.go` e `selection.go`. O evento Discovery registra inventário, seleção, motivos e prioridade sugerida. `provider.go` aceita, com consentimento, até cinco IDs do plano para reordenação. O Planner de `planner.go` continua como único criador de tarefas. O adaptador `local-project` produz observações limitadas ao inventário. A submissão passa por `evidence.go` antes de persistir o resultado. O painel exibe o estado gravado após cada item. Consulte [o protocolo Go](go-only.md) para distinguir os fluxos e retomar a execução.

## Fluxo e confiança

O supervisor é o único cliente com acesso ao estado. Goals é o papel que interpreta o pedido. Main representa o operador e mantém os limites da conversa. O cliente recebe o resultado do Planner, entrega o pacote ao especialista e revisa a proposta antes de submetê-la. O especialista não recebe um shell do supervisor, credenciais nem acesso direto ao banco. O fluxo manual usa exatamente os mesmos campos.

A CLI confia no operador local para atestar a autorização e a suficiência técnica. A identificação de um Worker protege contra envio à tarefa errada. O processo não autentica usuários remotos. Mantenha a pasta 0700 sob uma única identidade operacional. Um identificador de aprovação deve apontar para decisão humana verificável.

## Extensão

- **Troca de modelo.** Um cliente externo pode consumir `packet` e produzir o objeto de `submit`. Mantenha a validação no supervisor. Não envie código privado, credenciais ou contexto de outro projeto a serviços de terceiros.
- **Troca de ferramenta.** Preserve o identificador lógico do adaptador, seu isolamento, o catálogo de argumentos e os estados `completed`, `signal`, `unavailable`, `error` e `timeout`. Para um novo adaptador, registre-o em Workers e no controle de execução antes de expô-lo. Valide com entradas simuladas. O Planner continua escolhendo o domínio.
- **Limites.** A implementação reserva tokens por atribuição. O cliente hospedeiro deve respeitar o limite real. O histórico não mede custos de API. O registro HTTP incorpora metadados fornecidos. Não existe serviço de interceptação, captura de rede, execução remota ou agendador em segundo plano.

## Critérios de encerramento

Confira objetivo, ativos classificados, tarefas finalizadas, vínculos técnicos, falsos positivos, pendências e os dois relatórios. Mantenha o motivo de encerramento e registros de cobertura. Um novo ciclo após `resume` acrescenta eventos e preserva o relatório anterior.
