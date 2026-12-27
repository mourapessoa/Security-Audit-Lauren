# Lauren em um projeto que só aceita Go

A revisão usa um supervisor local e o agente que já atende ao desenvolvedor. Você pode deixar a ferramenta, a Skill e todo o estado fora do repositório do cliente. O binário é estático, usa apenas a biblioteca padrão e funciona sem compilador, Python, Node.js, SQLite, shell, rede ou servidor de IA. O julgamento dos artefatos continua com o agente ou revisor autorizado.

## Escolha o pacote

| Ambiente | Entrega | Verificação |
| --- | --- | --- |
| Linux x86-64 sem toolchain | [Executável e SKILL.md](../dist/lauren-go-1.1.0-linux-amd64.zip) | [SHA-256](../dist/lauren-go-1.1.0-linux-amd64.zip.sha256) |
| Compilação controlada, Go 1.25+ em Linux | [Fontes Go, testes e catálogos](../dist/lauren-go-1.1.0-source.zip) | [SHA-256](../dist/lauren-go-1.1.0-source.zip.sha256) |

Baixe a versão e o checksum em uma estação autorizada. Compare com uma cópia de confiança, verifique a integridade e extraia para uma pasta privada. Para a versão pronta, o executável é `lauren` e a entrada é `security-audit/SKILL.md`. A extração pode exigir restaurar a permissão de execução. Guarde a pasta da Skill no diretório de Skills do usuário fora do repositório, como `$HOME/.agents/skills/security-audit/`, se o host permitir. Evite duas cópias ativas de mesmo nome. Configure o caminho aprovado do binário para o agente.

Para compilar offline, use a raiz do **pacote de fontes** em uma área separada. A pasta oculta `.agents` contém os catálogos incorporados. Não adicione o módulo ao `go.mod` do cliente.

```sh
export GOWORK=off GOTOOLCHAIN=local GOPROXY=off CGO_ENABLED=0
go test ./...
go build -buildvcs=false -trimpath -ldflags='-s -w -buildid=' -o lauren ./cmd/lauren
./lauren version
./lauren demo
```

Para obter as instruções sem instalar a Skill, use `./lauren skill`. Na demonstração o motor recebe um pedido sintético, registra uma confirmação antecipada, pausa, retoma e valida outro controle. Em seguida compara uma segunda implementação que respeita a resposta do commit. O relatório deve conter um `FAILED` original, um `PASSED`, quatro evidências, `VERIFIED` no tratamento e `state` igual a `closed`. A demonstração utiliza uma pasta temporária e a remove ao terminar.

## Usar no Codex

> $security-audit Use o supervisor Go em modo go-only. Limite o escopo a orders.go e go.mod da fixture autorizada. Antes de iniciar, confirme a pasta privada do estado. Verifique o tratamento de erro no commit. Registre o que não puder ser comprovado. Não altere o projeto.

Para conduzir um caso pela CLI, consulte o [protocolo com exemplos JSON](../.agents/skills/security-audit/references/go-only.md). A seleção de linguagem ocorre por arquivo autorizado. A política `go-only` restringe os caminhos aceitos. `auto` permite vários perfis. A ferramenta não deduz as políticas de TI do cliente. A identificação de ferramentas consulta o PATH e não executa os programas encontrados. A leitura opcional de metadados calcula o hash do arquivo e, no caso de Go, contabiliza imports e diretivas de módulo simples. O limite de leitura é 2 MiB por arquivo e 16 MiB no total. Nomes desconhecidos não têm perfil.

## Limites e compatibilidade

- [Contrato compartilhado](../.agents/skills/security-audit/references/runtime.json) com roteamento, estados, orçamento, profundidade e perguntas. Os dois runtimes leem os mesmos catálogos. Em cada auditoria escolha **um** runtime e mantenha a mesma versão e os mesmos caminhos até concluir.
- O Go implementa o fluxo supervisionado e sequencial, gráficos de relacionamentos declarados e histórico, revisão por etapas, decisões de tratamento e relatórios JSON. O Worker recebe um pacote para revisão manual ou assistida. O executável não aplica mudanças nem interage com alvos.
- O modo Python mantém as simulações distribuídas, as hipóteses e cenários avançados, os adaptadores externos opcionais e os relatórios Markdown. Os estados SQLite e JSON não são intercambiáveis. Não há migração automática.
- O estado Go é uma revisão atômica de até 64 MiB com eventos, evidências, hash e bloqueio exclusivo por diretório. Use um diretório local privado distinto por supervisor. O hash detecta corrupção acidental. Quem controla o arquivo também pode recalculá-lo. Proteja o armazenamento e envie apenas resumos minimizados. São aceitos até 128 ativos e 2.000 itens iniciais, sujeitos aos limites de armazenamento e execução. Esses limites não representam capacidade medida.
- O laboratório e a distribuição pronta foram validados em Linux x86-64. Não há validação de macOS, Windows, outras arquiteturas ou implantação em clientes. A ferramenta não identifica uma vulnerabilidade automaticamente pela presença de um arquivo.
