# Kotlin e Java

Roteie pelo arquivo efetivo, inclusive em módulos JVM mistos. Um build Gradle ou Maven pode combinar linguagens. Confirme runtime, versão de biblioteca e ambiente em materiais autorizados. Em código Android, diferencie atividade, processo e serviço de backend. As linhas abaixo representam obrigações de conclusão verificáveis.

## Kotlin

Arquivos `.kt` e `.kts`. Um script Gradle Kotlin DSL orienta a revisão daquele script. Não atribua a linguagem do script a todas as classes do módulo.

| Tópico | Etapa que deve terminar | Verificação complementar |
| --- | --- | --- |
| `kotlin.nullability` | Tratar dados opcionais e platform types antes de decidir sobre acesso. | Conferir se a ausência do valor leva ao estado previsto pelo contrato, inclusive na fronteira Java. |
| `kotlin.cancellation` | Propagar o cancelamento da coroutine e concluir a limpeza de estado parcial. | Verificar se tratamento genérico de exceção ou runCatching preserva CancellationException. |
| `kotlin.scope` | Associar cada tarefa ao escopo responsável por supervisionar sua conclusão. | Conferir que falhas em filhos relevantes impedem confirmação prematura da operação. |
| `kotlin.flow` | Definir a identidade e a validade de cada emissão compartilhada do Flow. | Comparar encerramento da sessão com limpeza e reutilização do estado em cache. |
| `kotlin.data` | Revalidar campos sensíveis nas cópias de data classes e transições de DTO. | Comparar construtor, copy e projeção de saída com as permissões de quem chama. |
| `kotlin.transaction` | Garantir que as escritas após suspensão mantenham o contexto transacional correto. | Conferir se o mecanismo transacional usado suporta a fronteira de suspensão observada. |
| `kotlin.build` | Separar as variantes de depuração, teste e produção no build. | Comparar as configurações efetivas do artefato publicado com a política aprovada. |

Veja a [referência sobre nulabilidade](https://kotlinlang.org/docs/null-safety.html) e o [guia de cancelamento de coroutines](https://kotlinlang.org/docs/cancellation-and-timeouts.html).

## Java

Arquivos `.java`. Confirme a versão da JVM, a biblioteca de persistência e as regras do framework quando aplicáveis.

| Tópico | Etapa que deve terminar | Verificação complementar |
| --- | --- | --- |
| `java.resources` | Liberar conexões, streams e resultados em todos os caminhos de saída. | Verificar o fechamento via try-with-resources e o tratamento de erros suprimidos relevantes. |
| `java.transaction` | Confirmar ou desfazer a unidade de trabalho segundo a política do gerenciador. | Conferir os efeitos de exceções verificadas e a fronteira efetiva do proxy transacional. |
| `java.async` | Observar a conclusão de CompletableFuture e de tarefas delegadas. | Comparar a sinalização de sucesso com a propagação de falhas e o cancelamento. |
| `java.threadlocal` | Delimitar o contexto de identidade ao processamento de uma solicitação. | Verificar limpeza em finally e propagação explícita ao trocar de executor. |
| `java.serialization` | Aplicar os filtros e limites aprovados antes da reconstrução de objetos. | Comparar os filtros efetivos da JVM e do fluxo com os tipos necessários ao caso. |
| `java.jdbc` | Vincular parâmetros de JDBC e verificar o resultado da escrita. | Conferir contagem de linhas, escopo de tenant e confirmação antes de anunciar sucesso. |
| `java.authorization` | Cumprir a política de autorização no serviço que realiza a operação. | Verificar se as chamadas internas passam pelo mecanismo de proteção previsto pelo framework. |

Consulte a [filtragem de serialização no Java](https://docs.oracle.com/en/java/javase/21/core/serialization-filtering1.html) e o [guia de try-with-resources](https://docs.oracle.com/javase/tutorial/essential/exceptions/tryResourceClose.html). Valide o que se aplica à versão declarada. Não execute plugins ou builds durante a avaliação.
