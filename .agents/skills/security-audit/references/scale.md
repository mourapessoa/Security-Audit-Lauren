# Escala e recuperação

O Planner materializa a fila em SQLite. O padrão é sequencial. `parallel` pode variar de 1 a 8 e tarefas de um ativo ficam serializadas. `per_agent` e `per_tenant` controlam a capacidade. `depends_on` impõe ordem de conclusão dos pré-requisitos. As consultas `metrics`, `checklist` e `history` identificam ocupação, consumo reservado, cobertura e limitações. Se um Worker parar, confira seu último heartbeat, registre `fail` ou `cancel` e documente uma tentativa via `retry`.

A recuperação recarrega os eventos do SQLite. Cada retorno é transacional. Não publique o banco. O bloqueio de escrita do SQLite serializa transações no mesmo host. Não use cópias independentes desse banco para distribuir o mesmo trabalho.

Use `verify` no controle `concurrency.race` com `sample` igual a `{"threads":4,"atomic":true}`. O laboratório sincroniza até oito intenções com uma barreira e compara uma reserva de estoque unitário. Compare com `atomic:false`. O ensaio é isolado e a violação do invariante fica restrita ao modelo. Para capacidade estimada e falhas simuladas, consulte [modelagem distribuída](distributed-security.md).

Monitore itens aplicáveis, bloqueados e inconclusivos separadamente. O custo real do provedor depende da telemetria entregue. O motor não exige serviços, broker ou coletor de traces. A execução multi-host e a coleta OpenTelemetry exigiriam identidade entre processos, armazenamento compartilhado, política de retenção e justificativa de volume.

## Capacidade medida localmente

Para medir a distribuição de unidades sintéticas dentro de uma tarefa com permissão `simulate`, use o comando `simulate` com o ID e o Worker que o Planner retornou.

```json
{
  "task": "ID",
  "worker": "distributed",
  "model": {
    "mode": "workload", "count": 100, "assets": 12, "workers": 4,
    "queue_limit": 16, "timeout_s": 30, "memory_mb": 256, "fault": "none"
  }
}
```

O pool recebe 1 a 10.000 unidades, 1 a 10.000 ativos virtuais, 1 a 8 threads e fila de 1 a 256. Os limites de tempo (1 a 60 segundos) e memória (16 a 1.024 MiB) interrompem a admissão entre lotes. A memória é o pico do processo, com verificação cooperativa. A execução respeita a capacidade informada pelo sistema, a fila e a exclusividade de cada ativo no lote.

Use `fault` igual a `none`, `worker`, `database`, `provider`, `adapter`, `interrupt`, `saturation` ou `shared`. O laboratório usa SQLite temporário, rollback num erro de escrita injetado e uma retentativa para falhas simuladas recuperáveis. Em `interrupt` a conexão é fechada e reaberta para validar o checkpoint. Os erros de Worker, provedor e adaptador são sinais sintéticos. O ensaio mede o processamento interno local.

O resultado registra tempos, erros, esperas entre lotes, contagens de registros únicos e o hash do conjunto ordenado. Vincule `simulation` a uma evidência `control-test` em `submit` para conservar o vínculo com a tarefa. O mesmo modelo reenviado à mesma tarefa reutiliza o resultado. As métricas de volume, sozinhas, não comprovam uma vulnerabilidade.
