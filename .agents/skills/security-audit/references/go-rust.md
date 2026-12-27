# Go e Rust

Identifique primeiro a linguagem pelo caminho autorizado e confirme a versão no material fornecido. Em cada linha, compare a obrigação prevista com a última etapa comprovada. A terceira coluna orienta a conferência complementar. Um comentário de trabalho pendente ou uma chave no manifesto pode justificar leitura de contexto. Só abra o ciclo se a etapa obrigatória estiver identificada e houver indício verificável de execução incompleta.

## Go

Arquivos `.go`, `go.mod`, `go.sum` e `go.work`. Associe os arquivos à unidade de compilação e examine as restrições de build. Um manifesto não comprova execução em produção.

| Tópico | Etapa que deve terminar | Verificação complementar |
| --- | --- | --- |
| `go.context` | Propagar o contexto da requisição até a dependência e liberar o cancelamento. | Comparar o prazo do chamador com a operação de banco e a saída por cancelamento. |
| `go.errors` | Tratar o erro retornado antes de usar o valor ou responder com sucesso. | Verificar se um erro de escrita, fechamento ou Commit chega ao responsável pela decisão. |
| `go.transaction` | Concluir a transação sql.Tx com confirmação válida ou rollback no caminho de erro. | Conferir se todas as escritas pertencem à mesma transação e se o sucesso aguarda o Commit. |
| `go.http` | Limitar o corpo recebido e validar o contrato antes de iniciar efeitos. | Conferir se a rejeição do handler encerra a função antes de qualquer escrita. |
| `go.goroutine` | Vincular a tarefa assíncrona a um dono, término e caminho de cancelamento. | Reconciliar os envios no canal com encerramento dos consumidores e liberação dos recursos. |
| `go.race` | Proteger leitura, decisão e atualização do estado compartilhado como uma unidade. | Verificar se a sincronização preserva o invariante em todos os acessos e entre réplicas. |
| `go.module` | Conciliar as dependências efetivas com o módulo e o workspace de entrega. | Conferir versões e substituições efetivas no artefato aprovado. |

Consulte a [documentação de cancelamento de operações](https://go.dev/doc/database/cancel-operations) e o [guia de detecção de data races](https://go.dev/doc/articles/race_detector). Uma execução de teste só informa os caminhos exercitados.

## Rust

Arquivos `.rs`, `Cargo.toml` e `Cargo.lock`. Diferencie biblioteca, binário, build script e combinações de features efetivamente habilitadas.

| Tópico | Etapa que deve terminar | Verificação complementar |
| --- | --- | --- |
| `rust.result` | Propagar ou tratar cada Result antes de confirmar o efeito externo. | Conferir o contrato de erro do chamador e o registro de falhas descartadas. |
| `rust.unsafe` | Declarar e manter os invariantes de cada limite unsafe ou FFI. | Conferir tamanho, validade, propriedade e tempo de vida nos lados da fronteira. |
| `rust.drop` | Finalizar recursos que exigem persistência ou confirmação explícita. | Verificar como a função trata uma falha de flush ou de confirmação antes do Drop. |
| `rust.async` | Definir o estado da operação se o futuro for cancelado durante uma espera. | Reconciliar os efeitos persistidos antes e depois do await com a política de retomada. |
| `rust.locks` | Preservar o invariante sob Arc, Mutex, RwLock ou operações atômicas. | Verificar a duração do guarda e a recuperação documentada depois de um erro. |
| `rust.serde` | Validar a representação desserializada ao convertê-la para o domínio. | Conferir se valores padrão e variantes opcionais conservam as restrições de negócio. |
| `rust.features` | Confirmar quais funcionalidades do crate chegam ao artefato publicado. | Comparar features transitivas e de desenvolvimento com a configuração conferida. |

Use o [capítulo sobre Unsafe Rust](https://doc.rust-lang.org/book/ch20-01-unsafe-rust.html) e a [referência de features do Cargo](https://doc.rust-lang.org/cargo/reference/features.html). Não rode build scripts, testes ou dependências do alvo no ciclo de revisão.
