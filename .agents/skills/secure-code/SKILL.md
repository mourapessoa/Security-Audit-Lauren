---
name: secure-code
description: >-
  Apply secure coding guardrails before editing web apps, API routes, database policies, authentication,
  JWTs, sessions, payments, webhooks, file uploads, secrets, DNS, headers or AI tools. Use for hardening
  and reviewing code or authorized reports in Supabase, Next.js, React, Node.js, JavaScript, TypeScript,
  Python, PHP, Go, Rust, Kotlin and Java. Use antes de programar para prevenir falhas de segurança
  e revisar permissões, dados e integrações.
---

# Secure Code

Answer in the user's language. Keep IDs, status values and CLI field names unchanged when translating the report.

Identifique a mudança, os dados envolvidos e a fronteira entre cliente, servidor e terceiros. Confira stack e versões antes de escolher regras. Para revisão formal, evidências e progresso por controle, consulte a Skill `security-audit` quando disponível. Use `/security-audit` no Claude Code ou `$security-audit` no Codex. Resolva as referências a partir da pasta desta Skill.

Em Go, Rust, Kotlin ou Java, aplique também os [critérios de finalização por linguagem](references/vectors.md#conclusão-por-linguagem). Confira se cada operação iniciada é finalizada ou compensada nos caminhos de erro, cancelamento e retorno antecipado.

## 1. Prevenir

Antes de escrever ou editar código, identifique o controle aplicável em [vetores e exemplos](references/vectors.md). Projete o caso permitido e o caso negado com dados fictícios. Entregue a implementação segura e valide os dois casos.

1. Mantenha segredos no servidor em variáveis privadas ou cofre. Exclua arquivos locais de segredos do Git e mantenha exemplos vazios. Trate prefixos públicos como dados do navegador.
2. Derive identidade, papel e organização de contexto verificado. Recalcule preços, totais, créditos e permissões com dados autoritativos.
3. Confira sessão, função, objeto e campos permitidos para cada ação. Verifique papéis administrativos no servidor.
4. Use RLS em tabelas expostas com dados de usuários. Restrinja cada operação a políticas revisadas de identidade, organização e propriedade. Conserve credenciais privilegiadas no servidor.
5. Parametrize SQL. Selecione nomes estruturais por catálogo. Codifique saídas pelo contexto e sanitize HTML permitido. Evite avaliação dinâmica de entradas como código, comando, template ou caminho.
6. Prefira sessão de navegador em cookie HttpOnly, Secure e SameSite adequado, com defesa CSRF. Gere identificadores com CSPRNG. Renove após autenticação e invalide no logout.
7. Use biblioteca mantida para JWT com algoritmos fixos, assinatura obrigatória, emissor, audiência, limites temporais e tipo correto de chave. Rejeite tokens sem assinatura. Para HS256 use chave aleatória de pelo menos 32 bytes.
8. Defina CSP, proteção de enquadramento, HSTS após conferência de HTTPS e nosniff. Use CORS por origem autorizada quando houver credenciais.
9. Limite login, cadastro, OTP, recuperação e endpoints de IA. Aplique orçamento por organização, usuário, custo e tokens. Mantenha a chave do provedor no backend.
10. Valide assinatura do webhook pelo protocolo do provedor antes dos efeitos. Para HMAC use corpo original, segredo obrigatório, comparação em tempo constante, janela temporal e deduplicação do ID.
11. Confirme nome, origem, mantenedor e integridade do pacote. Fixe versões, dependências, ações de CI por SHA e imagens por digest. Use SRI para recursos estáticos elegíveis.
12. Limite uploads por tamanho, conteúdo e tipo real. Isole os objetos em armazenamento privado sem execução. Restrinja destinos e redirecionamentos de chamadas externas, incluindo redes internas e metadados.
13. Desative depuração e arquivos privados na publicação. Restrinja documentação, introspecção e mapas conforme a política. Minimize logs e mensagens.
14. Preserve saldo, estoque, cupons e cotas com escrita condicional, transação, bloqueio apropriado ou constraint. Teste concorrência em laboratório.
15. Use correspondência exata de destinos OAuth e redirecionamentos por identificador previamente registrado.
16. Valide estrutura, tipo, tamanho e regras de negócio no servidor. Use o validador de esquema adotado pelo projeto.
17. Projete campos de resposta, imponha paginação e evite cache compartilhado de dados privados. Para respostas sensíveis prefira `Cache-Control: private, no-store`.
18. Confirme suporte do runtime, Lockfile e avisos aplicáveis. Autentique WebSocket no handshake, valide origem e reavalie permissão por mensagem. Minimize dados destinados à IA e verifique finalidade e autorização.

## 2. Detectar

Em uma auditoria, a primeira etapa é somente leitura. Não altere código ou configurações. Use uma cópia local autorizada e sanitizada, sem interagir com produção, acessar dados reais de clientes, revelar credenciais ou executar testes externos. Entregue o relatório e aguarde aprovação explícita do usuário para cada correção. Retomar a sessão ou trocar de agente mantém essas regras.

Siga o [playbook](references/code-review-playbook.md). Comece pelo código autorizado. Confira contexto, versão e controles compensatórios. Para aplicação em operação, use relatórios, inventário de deploy e respostas sanitizadas fornecidos pelo responsável. Para provar isolamento, use usuários fictícios e uma política explícita em laboratório. Evite sondagens, dados reais e uso de segredos encontrados.

Um prefixo público pode conter um identificador legítimo. Uma chave publicável do Supabase requer avaliação das políticas efetivas. Avalie a separação entre servidor e navegador por nomes de variáveis, relações de importação e metadados de build previamente sanitizados. Mantenha valores de credenciais, arquivos de segredos e bundles brutos fora da conversa e dos resultados de ferramentas. Se faltar evidência segura, solicite uma representação sem valores e marque a limitação. CORS amplo em conteúdo público sem credenciais, HTML sanitizado, preço recalculado e erros exclusivos de desenvolvimento exigem avaliação contextual.

Use o [modelo de relatório](references/audit-report-template.md). Classifique evidência insuficiente como plausível ou inconclusiva. Documente a verificação que falta.

## 3. Corrigir

Se o usuário pediu implementação, inclua as proteções no código solicitado. Numa auditoria inicial, proponha um ajuste por vez e obtenha autorização de correção. Trabalhe em ambiente isolado, mostre o diff, execute a regressão e repita a mesma prova. Para rotação ou revogação, RLS de produção, migrações, reescrita ampla, DNS, histórico Git e ações destrutivas, entregue o plano ao responsável e não faça a operação em produção. Remover uma credencial do código não revoga seu valor.

Para outros agentes, adapte o modo de prevenção às instruções do projeto somente a pedido do responsável.
