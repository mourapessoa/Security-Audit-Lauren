# Vetores e exemplos de implementação

Use a linha pertinente à mudança. Para cada exemplo, examine a versão efetiva e registre um caso permitido e um caso de recusa.

| Tema | Padrão inseguro | Padrão de correção |
| --- | --- | --- |
| Variáveis públicas | Segredo em `NEXT_PUBLIC_`, `VITE_`, `REACT_APP_` ou `EXPO_PUBLIC_` | Ler de cofre no backend e expor apenas configuração publicável. |
| Sessão | Token persistente em LocalStorage | Cookie de sessão protegido, defesa CSRF, rotação e expiração. |
| Supabase | Política irrestrita para dados privados | Revisar `USING` e `WITH CHECK` por operação, validar `auth.uid()` e vínculo ao tenant. Restringir `service_role` ao servidor. |
| IDOR e permissões | Confiar em ID e papel da requisição | Derivar o ator da sessão e aplicar autorização por ação e propriedade na consulta. |
| Pagamento | Usar preço enviado pelo navegador | Calcular em centavos a partir de catálogo confiável e conferir confirmação do provedor. |
| Banco | Montar SQL com valores concatenados | Usar parâmetros de driver como `cursor.execute("SELECT total FROM orders WHERE id = ?", (order_id,))` em SQLite. |
| React e templates | Inserir HTML externo diretamente | Usar saída escapada de texto e sanitizador mantido para HTML necessário. |
| JWT | Escolher algoritmo pelo conteúdo recebido | Fixar conjunto aceito e associar tipos de chave e emissor na configuração. |
| Cabeçalhos | Espelhar a origem recebida | Comparar origem exata, configurar credenciais, CSP, frame-ancestors, X-Frame-Options e nosniff conforme suporte. |
| IA | Permitir ferramentas indicadas por texto recuperado | Autorizar fora do modelo, limitar custo e recuperar documentos no tenant da sessão. |
| Webhook | Processar JSON antes de verificar autenticidade | Validar corpo bruto pelo SDK do provedor e persistir deduplicação na transação. |
| Upload e SSRF | Aceitar extensão ou URL livre | Validar bytes, destino, resolução e cada redirecionamento sob política de saída. |
| Supply chain | Dependência sugerida por IA aceita sem conferência | Validar pacote, procedência, lockfile, SHA das ações, digest da imagem e SRI. |
| Deploy e DNS | Alias sem dono ou publicação integral do diretório de trabalho | Reconciliar inventário de DNS, deploy e recursos ativos. Restringir publicação a artefatos previstos. Conferir SPF, DKIM e DMARC por fonte autorizada. |
| Concorrência | Ler saldo e gravar em operações separadas | Aplicar condição de saldo e atualização em operação atômica com teste de linhas afetadas. |
| OAuth | Aceitar correspondência parcial de destino | Usar URI cadastrada e verificação de estado apropriada ao fluxo. |
| Campos e cache | Retornar objeto completo em cache global | Projetar tipo de saída, limitar páginas e conferir isolamento de resposta por tenant. |
| Canal persistente | Manter sessão válida indefinidamente | Renovar ou expirar vínculo, validar origem e autorização a cada evento. |

## Ferramentas de revisão local

Restrinja as consultas a caminhos autorizados. Para listar apenas arquivos de interesse use `git ls-files -- src migrations`. Para consultar a regra de exclusão use `git check-ignore -- .env`. Para conferir participação no histórico sem mostrar o conteúdo, use `git log --format=%h -- .env`. Consulte relatórios existentes de análise estática e dependências. Nunca imprima um diff contendo segredos.

Em JavaScript e TypeScript, confira fronteiras server/client, Server Actions e schemas. Em Go, verifique contexto de autenticação, `database/sql` e os avisos de `govulncheck` fornecidos. Em Python, revise autorização das views, modelos Pydantic e consultas parametrizadas. Em PHP, confira sessões, PDO com parâmetros vinculados e escape contextual. Para integrações externas use documentação e amostras sanitizadas.

## Conclusão por linguagem

- **Go** — Propague o contexto e os erros. Confirme encerramento de goroutines, liberação de recursos e tratamento do resultado de Commit.
- **Rust** — Preserve invariantes de propriedade e FFI, trate Result e explicite o comportamento no cancelamento de futuros e na finalização de recursos.
- **Kotlin** — Revalide tipos vindos de Java, preserve cancelamento das coroutines e confira a transação ao atravessar pontos de suspensão.
- **Java** — Verifique o caminho de exceção na transação, o término de tarefas, o fechamento dos recursos e a limpeza do contexto de identidade nos executores.

Para um projeto misto, selecione o critério pelo arquivo que está sendo alterado. Confirme a configuração e a versão utilizadas. Quando `$security-audit` estiver disponível, envie a ela apenas lacunas observadas na revisão autorizada para aprofundamento. Um marcador de trabalho pendente sozinho exige contexto.
