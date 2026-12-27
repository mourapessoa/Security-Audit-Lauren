# Python, JavaScript, TypeScript e PHP

Aplique a tabela apenas aos caminhos do pacote autorizado. Confirme o framework e o formato dos testes nos artefatos do projeto. Um manifesto indica a cadeia de ferramentas e pode acompanhar outras linguagens.

| Tópico | Etapa que deve terminar | Verificação complementar |
| --- | --- | --- |
| `python.context` | Garantir a saída do contexto e o fechamento dos recursos. | Comparar a saída normal com uma exceção e o cancelamento de uma tarefa. |
| `python.transaction` | Concluir ou desfazer a unidade de trabalho antes da resposta. | Conferir a propagação da falha de commit em fixture sintética. |
| `javascript.promise` | Aguardar a operação assíncrona necessária antes de responder. | Conferir a rejeição da promessa e a unicidade da resposta. |
| `javascript.boundary` | Separar valores públicos dos objetos internos. | Comparar as chaves da resposta serializada com o contrato. |
| `typescript.schema` | Validar dados recebidos em tempo de execução antes de usá-los. | Conferir o tratamento de valores ausentes sem confiar apenas no tipo estático. |
| `typescript.result` | Tratar variantes de erro e cancelamento antes de indicar sucesso. | Comparar o contrato discriminado com as saídas efetivas. |
| `php.transaction` | Encerrar a transação de forma explícita e propagar exceções. | Conferir rollback e tratamento de erros da conexão na amostra. |
| `php.response` | Finalizar a decisão de acesso antes da escrita da resposta. | Conferir o encerramento do fluxo após uma negativa. |
