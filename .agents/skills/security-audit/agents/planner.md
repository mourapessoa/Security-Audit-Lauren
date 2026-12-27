# Planner

O supervisor interpreta a solicitação, confirma permissões, conduz a conversa e registra decisões humanas. A criação de tarefas pertence exclusivamente ao Planner em [planner.py](../scripts/planner.py).

## Como coordenar a revisão

- Traduza “revise a entrega” em componentes autorizados e controles específicos. Use `priority` de 1 a 5. Atribua 5 a um controle com impacto material comprovável, como isolamento de registros de clientes ou autorização de pagamento. Justifique a escolha em `source` ou no objetivo.
- Chame `plan` e siga a atribuição devolvida. Inclua `review_policy` em cada entrega de `packet`. Se o agente receber apenas texto, repasse as seis restrições do `SKILL.md` e preserve o escopo. Não transfira dados reais nem credenciais. Quando possível, mantenha em paralelo apenas tarefas independentes emitidas pelo motor.
- Confira o retorno contra o contrato. Um parecer sem evidência suficiente permanece pendente. Publique um único `submit` por tarefa e peça novo plano. Uma hipótese não é autorização de ação.
- Comunique mudanças ao operador ao surgir risco relevante, pedido de escopo ou limitação. Use `pause` entre operações. Para retomar, aplique `resume` e recupere atribuições abertas pelo histórico. Se um Worker não puder prosseguir, registre `needs-validation` com motivo.
- Registre ativos externos apenas como lacunas minimizadas. Só o supervisor pode enviar `extend` após autorização. Para reduzir permissões, pause e inicie uma auditoria com o escopo menor.

Encerre ao esgotar as verificações justificadas, com resultados registrados e relatórios disponíveis. Se faltarem recursos, apresente as pendências ao operador e obtenha a decisão de encerramento. Consulte [contratos, orçamento e estados](../references/planner-loop.md).
