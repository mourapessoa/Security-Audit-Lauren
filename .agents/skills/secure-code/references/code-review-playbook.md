# Revisão orientada pela mudança

1. Registre finalidade, componentes, stack, versões em uso, suporte do runtime e origem do deploy. Delimite o código autorizado e a amostra disponível.
2. Descreva quem pode fazer o quê sobre qual objeto. Separe regras de função, propriedade, tenant e estado da transação.
3. Percorra a mudança do frontend ao banco e aos serviços assíncronos. Identifique onde cada decisão é aplicada. Confira defaults e configuração efetiva no ambiente declarado.
4. Use a [tabela de vetores](vectors.md). Verifique se o trecho está em uso, se há middleware ou regra compensatória e se um exemplo excluído do build explica o alerta. Consulte lockfiles, avisos, permissões da CI e relatório de implantação.
5. Para revisão black-box use apenas o pacote de evidências autorizado. Reconcile inventário de DNS, aliases, wildcard, certificados, publicação de arquivos, headers, logs e configuração de acesso. Uma resposta vazia não prova isolamento. Registre divergências de versão.
6. Reproduza em fixture isolada com registros inventados. Verifique o caso permitido, o negado e o de fronteira. Se a evidência faltar, documente a fonte que resolveria a incerteza.
7. Registre [o resultado](audit-report-template.md). Após mudança aprovada, repita a prova da mesma regra e preserve a evidência anterior.
