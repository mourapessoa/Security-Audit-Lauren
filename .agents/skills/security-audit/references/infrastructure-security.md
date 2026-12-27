# Infraestrutura e execução local

Comece por arquitetura, versão, configuração declarada e evidência efetiva. Reconcile SSH, serviços, permissões, TLS, contêiner, firewall, telemetria e evidências de recuperação. Trate Nmap, Wireshark, Nessus, Checkov, OWASP Dependency-Check, ZAP e Burp como fontes de relatórios já autorizados. A falta de dependência ou acesso deve aparecer como limitação.

Para uma tarefa `RUNNING` que autorize o adaptador, execute a partir da skill, substituindo os valores pelos IDs e caminhos da tarefa. Exemplo para dependências.

```bash
bash scripts/dependency-audit.sh --project "$projeto" --state "$estado" --audit "$auditoria" --task "$tarefa" --worker vulnerability
```

- `dependency-audit.sh` usa Trivy no sistema de arquivos com base offline em `/var/cache/trivy/db`. Registre idade da base. Sem base, marque o controle pendente.
- `secrets-audit.sh` usa Gitleaks local em modo de diretório, com redação. Não cobre histórico Git.
- `static-analysis.sh` usa Semgrep com uma regra de revisão de subprocesso Python. Uma correspondência exige leitura contextual.

Os comandos delegam ao motor, exigem Bash, Python e Bubblewrap em Linux com namespaces funcionais. Ele permite 64 arquivos individuais, 4 MiB cada e 32 MiB por conjunto. Links e arquivos especiais são recusados. O snapshot é temporário e montado somente para leitura. O processo usa ambiente limpo, parâmetros fixos, rede isolada e timeout de 60 segundos. Use apenas binários confiáveis das pastas do sistema. A saída bruta é descartada. O retorno JSON indica conclusão, pista ou limitação. Código de saída 2 indica falha, pré-requisito ou recusa. Não instale nada automaticamente.

Um segundo pedido de execução do mesmo adaptador na tarefa recupera o resultado anterior. Para repetir, registre motivo e nova tentativa elegível. Nunca conclua segurança a partir do código de saída.
