# Escala e recuperação

O Planner materializa a fila em SQLite. O padrão é sequencial. `parallel` pode variar de 1 a 8 e tarefas de um ativo ficam serializadas. `per_agent` e `per_tenant` controlam a capacidade. `depends_on` impõe ordem de conclusão dos pré-requisitos. As consultas `metrics`, `checklist` e `history` identificam ocupação, consumo reservado, cobertura e limitações. Se um Worker parar, confira seu último heartbeat, registre `fail` ou `cancel` e documente uma tentativa via `retry`.

A recuperação recarrega os eventos do SQLite. Cada retorno é transacional. Não publique o banco. O bloqueio de escrita do SQLite serializa transações no mesmo host. Não use cópias independentes desse banco para distribuir o mesmo trabalho.

Use `verify` no controle `concurrency.race` com `sample` igual a `{"threads":4,"atomic":true}`. O laboratório sincroniza até oito intenções com uma barreira e compara uma reserva de estoque unitário. Compare com `atomic:false`. O ensaio é isolado e a violação do invariante fica restrita ao modelo. Para capacidade estimada e falhas simuladas, consulte [modelagem distribuída](distributed-security.md).

Monitore itens aplicáveis, bloqueados e inconclusivos separadamente. O custo real do provedor depende da telemetria entregue. O motor não exige serviços, broker ou coletor de traces. A execução multi-host e a coleta OpenTelemetry exigiriam identidade entre processos, armazenamento compartilhado, política de retenção e justificativa de volume.
