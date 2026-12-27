# Lauren em um projeto que só aceita Go

A revisão usa um supervisor local e o agente que já atende ao desenvolvedor. Você pode deixar a ferramenta, a Skill e todo o estado fora do repositório do cliente. O binário é estático, usa apenas a biblioteca padrão e funciona sem compilador, Python, Node.js, SQLite, shell, rede ou servidor de IA. O julgamento dos artefatos continua com o agente ou revisor autorizado.

## Escolha o pacote

| Ambiente | Entrega | Verificação |
| --- | --- | --- |
| Windows x64 | [lauren.exe e SKILL.md](https://raw.githubusercontent.com/mourapessoa/Security-Audit-Lauren/v1.2.4/dist/lauren-go-1.2.4-windows-amd64.zip) | [SHA-256](https://raw.githubusercontent.com/mourapessoa/Security-Audit-Lauren/v1.2.4/dist/lauren-go-1.2.4-windows-amd64.zip.sha256) |
| Linux x86-64 sem toolchain | [Executável e SKILL.md](../dist/lauren-go-1.2.4-linux-amd64.zip) | [SHA-256](../dist/lauren-go-1.2.4-linux-amd64.zip.sha256) |
| Compilação controlada, Go 1.25+ em Linux | [Fontes Go, testes e catálogos](../dist/lauren-go-1.2.4-source.zip) | [SHA-256](../dist/lauren-go-1.2.4-source.zip.sha256) |

Baixe a versão e o checksum em uma estação autorizada. Compare com uma cópia de confiança, verifique a integridade e extraia para uma pasta privada. A entrada da Skill é `security-audit/SKILL.md`. No Linux, a extração pode exigir restaurar a permissão de execução do arquivo `lauren`. Guarde a pasta da Skill no diretório de Skills do usuário fora do repositório, como `$HOME/.agents/skills/security-audit/`, se o host permitir. Evite duas cópias ativas de mesmo nome. Configure o caminho aprovado do binário para o agente.

### Windows x64

Baixe o [ZIP para Windows](https://raw.githubusercontent.com/mourapessoa/Security-Audit-Lauren/v1.2.4/dist/lauren-go-1.2.4-windows-amd64.zip) e o [arquivo SHA-256](https://raw.githubusercontent.com/mourapessoa/Security-Audit-Lauren/v1.2.4/dist/lauren-go-1.2.4-windows-amd64.zip.sha256) na mesma pasta. Abra o PowerShell nessa pasta. O exemplo verifica o ZIP antes de extrair e usa um diretório novo no perfil local.

```powershell
$zip = "lauren-go-1.2.4-windows-amd64.zip"
$esperado = ((Get-Content -LiteralPath "$zip.sha256" -ErrorAction Stop) -split '\s+')[0]
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256 -ErrorAction Stop).Hash -ne $esperado) {
    throw "O SHA-256 do ZIP diverge do valor publicado."
}
$pasta = Join-Path $env:LOCALAPPDATA "Lauren\1.2.4"
if (Test-Path -LiteralPath $pasta) { throw "Escolha uma pasta nova." }
Expand-Archive -LiteralPath $zip -DestinationPath $pasta -ErrorAction Stop
$lauren = Join-Path $pasta "lauren.exe"
& $lauren version
& $lauren demo
```

Na mesma sessão, entre na raiz do projeto autorizado e rode `& $lauren audit .`. Para usar o comando curto nesta sessão, execute `$env:Path = "$pasta;$env:Path"` e depois `lauren audit .`. Veja o [exemplo com arquivos fictícios](../examples/audit-cli.md#windows-powershell).

O histórico padrão fica em `%USERPROFILE%\.lauren`. Use uma unidade fixa local com NTFS. Deixe o executável criar a pasta e configurar as permissões da sua conta. Se uma pasta anterior for recusada, indique uma pasta **nova** com `--state` fora do projeto. O executável recusa caminhos de rede e junções na raiz. O pacote x64 é distribuído sem assinatura Authenticode. Respeite as regras de execução da sua organização.

### Compilação em Linux

Para compilar offline, use a raiz do **pacote de fontes** em uma área separada. A pasta oculta `.agents` contém os catálogos incorporados. Não adicione o módulo ao `go.mod` do cliente.

```sh
export GOWORK=off GOTOOLCHAIN=local GOPROXY=off CGO_ENABLED=0
go test ./...
go build -buildvcs=false -trimpath -ldflags='-s -w -buildid=' -o lauren ./cmd/lauren
./lauren version
./lauren demo
```

Para obter as instruções sem instalar a Skill, use `./lauren skill`. Na demonstração o motor recebe um pedido sintético, registra uma confirmação antecipada, pausa, retoma e valida outro controle. Em seguida compara uma segunda implementação que respeita a resposta do commit. O relatório deve conter um `FAILED` original, um `PASSED`, quatro evidências, `VERIFIED` no tratamento e `state` igual a `closed`. A demonstração utiliza uma pasta temporária e a remove ao terminar.

## Auditoria automática local

Com o executável no `PATH`, use `lauren audit .` na raiz do projeto autorizado. O argumento posicional também aceita outro diretório local. A chamada concede ao motor autorização de leitura desse recorte e de gravação do histórico privado. Se a permissão cobrir apenas uma lista de arquivos, utilize `init` e o protocolo supervisionado. Para experimentar sem projeto real, veja o [exemplo com material sintético](../examples/audit-cli.md).

### O que o comando verifica

1. **Inventário.** Percorre diretórios aninhados, incluindo subprojetos. Resume o conjunto como um ativo lógico. Identifica Go, Rust, Kotlin, Java, JavaScript, TypeScript, Python e PHP pelos perfis disponíveis. Conta arquivos, entradas excluídas, conteúdos lidos, manifestos, falhas de leitura e sinais de uso. Os contadores de linguagens podem incluir manifestos.
2. **Seleção.** Nomes de caminhos, imports Go e menções a frameworks em manifestos ajudam a selecionar áreas como APIs, persistência, pagamentos, IA, containers, filas e mobile. Essas pistas podem vir de exemplos ou comentários. O JSON registra `selection.checks` e `selection.reasons`. `standard` usa o roteiro essencial, `deep` é o padrão e inclui entrega e controles adicionais. `expert` amplia as relações entre camadas e serviços quando há indícios.
3. **Avaliação.** O mesmo Planner do fluxo supervisionado distribui os itens. Há oito [controles locais](../.agents/skills/security-audit/references/vulnerability-checklist.md) para o recorte, artefatos de teste, CODEOWNERS, CI, SECURITY.md, cabeçalhos Go, estrutura mínima de manifestos e presença de arquivos de resolução. Cada item aplicável registra uma evidência de metadados. Um manifesto inválido, um arquivo ausente ou uma amostra incompleta requer revisão. Avalie as convenções do workspace antes de concluir que existe um problema.
4. **Relatório.** `processed` inclui itens inconclusivos. `reviewed` soma `PASSED` e `FAILED`. O modo automático só concede `PASSED` a critérios objetivos comprovados. Questões de negócio, segurança em execução e testes sem prova ficam em `NEEDS_REVIEW` com recomendação. O encerramento do ciclo é independente do tratamento de achados. O fluxo supervisionado pode registrar um achado com evidências e acompanhar a correção até o reteste.

O executável inclui o [escudo da Lauren](../examples/audit-cli.md#escudo-no-terminal). Em um terminal interativo, `lauren audit .` mostra a versão e indica se a auditoria é nova ou retomada. Use `NO_COLOR=1` para manter o desenho sem cores ou `--no-banner` para ocultá-lo. O escudo é omitido com `--format json`, `TERM=dumb` ou `stderr` em arquivo ou pipe.

O painel atualiza `stderr` depois de cada gravação. Em um terminal interativo há uma barra de progresso. Em CI ou com `TERM=dumb` sai uma linha por item. `stdout` recebe o relatório em texto ou JSON. O código de saída 0 indica relatório produzido, inclusive com pendências. O código 2 indica interrupção ou parâmetros recusados.

### Estado, retomada e limites

```sh
lauren audit . --audit entrega-42 --depth deep --format json
lauren audit . --audit entrega-42 --resume
lauren report --project . --state "$HOME/.lauren" --audit entrega-42
```

O ID automático aparece na linha `Inventário local` do painel. A opção `--state DIR` substitui `~/.lauren`. Escolha uma pasta privada local fora do projeto, com diretório pai existente. Use modo 0700 no Linux ou a pasta privada criada pela Lauren no Windows. Grave também qualquer redirecionamento do relatório fora da árvore analisada. Cada resultado, com evidências e eventos, é gravado atomicamente. Após interrupção use a mesma versão, raiz, ID e diretório de estado. A retomada confere o inventário, reutiliza a ordem original e pula os itens já gravados. Uma mudança detectada exige novo ID. Se um operador pausou o estado, use o protocolo de retomada autorizado antes de continuar. `report` pode recuperar o registro anterior mesmo após mudanças nos arquivos.

- Até 25.000 entradas visitadas, incluindo a raiz, com 2 MiB por arquivo lido e 32 MiB totais de conteúdo. Falhas de leitura e o limite de entradas aparecem no relatório e suspendem aprovações automáticas.
- Lê conteúdo apenas de fontes `.go` para cabeçalhos e de `go.mod`, `package.json`, `composer.json`, `Cargo.toml`, `pyproject.toml`, `requirements.txt`, `pom.xml`, `build.gradle` e `build.gradle.kts` para sinais e verificações de formato quando suportadas. A impressão do inventário considera nome, tamanho e data dos arquivos incluídos, mais o hash dos conteúdos lidos. Um arquivo analisado só por metadados pode mudar sem alterar esses indicadores.
- Exclui links, arquivos não regulares, entradas ocultas exceto `.github` e `.gitlab-ci.yml` na raiz, diretórios comuns de dependências e build e alguns formatos privados. Cada diretório ignorado conta uma vez. O estado preserva resumos e hashes, sem texto do projeto ou lista bruta de caminhos. Proteja também os resumos, pois podem revelar tecnologias utilizadas.
- O comando não compila, não instala pacotes, não executa testes do projeto, não contata sistemas auditados e não edita arquivos da aplicação. Para aprofundar lacunas, inicie uma revisão supervisionada limitada aos artefatos autorizados.

### Priorização opcional com IA

Use apenas com permissão para compartilhar os IDs selecionados, que podem indicar áreas funcionais do projeto. Substitua `NOME` por um modelo disponível com suporte a JSON. Para OpenAI, configure `OPENAI_API_KEY` por um gerenciador de segredos. Para Ollama, escolha um modelo instalado localmente e verifique a política de saída do serviço.

```sh
lauren audit . --provider openai --model NOME --allow-ai
lauren audit . --provider ollama --model NOME --allow-ai
```

Sem as opções, a execução é offline. A CLI faz no máximo uma solicitação em uma auditoria nova. Usa a [Responses API da OpenAI](https://developers.openai.com/api/docs/guides/text) com `store=false` ou a [API generate do Ollama](https://docs.ollama.com/api/generate) em `127.0.0.1:11434`. O prompt contém instruções fixas e IDs de controles. A CLI envia também o nome do modelo e as opções do pedido. Não inclua dados do cliente no nome do modelo. A conexão HTTPS precisa de certificados de confiança no sistema. O provedor pode cobrar pela chamada.

O modelo só recomenda até cinco IDs distintos já presentes. A lista final conserva todos os itens e o Planner continua responsável pela distribuição. O limite de resposta é 64 KiB, com timeout de 15 segundos e sem seguir redirecionamentos. O campo `advice.status` pode indicar `offline`, `applied`, `missing-key`, `unavailable` ou `invalid-response`. Na ausência de recomendação válida, o plano original continua. A retomada usa o estado salvo e dispensa nova chamada.

## Usar no Claude Code, Codex ou outro agente

Na conversa do Claude Code, comece o pedido com `/security-audit`. No Codex, use `$security-audit`. Outros clientes podem carregar a pasta `security-audit` conforme o [guia de instalação](installation.md). A primeira revisão é somente leitura sobre uma cópia local e sanitizada. Produção, dados reais de clientes, exposição de credenciais e testes externos ficam fora do escopo. Apresente cada correção e aguarde aprovação específica antes de editar em desenvolvimento.

> $security-audit Use o supervisor Go em modo go-only. Limite o escopo a orders.go e go.mod da fixture autorizada. Antes de iniciar, confirme a pasta privada do estado. Verifique o tratamento de erro no commit. Registre o que não puder ser comprovado. Não altere o projeto.

Para conduzir um caso pela CLI, consulte o [protocolo com exemplos JSON](../.agents/skills/security-audit/references/go-only.md). A seleção de linguagem ocorre por arquivo autorizado. A política `go-only` restringe os caminhos aceitos. `auto` permite vários perfis. A ferramenta não deduz as políticas de TI do cliente. A identificação de ferramentas consulta o PATH e não executa os programas encontrados. A leitura opcional de metadados calcula o hash do arquivo e, no caso de Go, contabiliza imports e diretivas de módulo simples. O limite de leitura é 2 MiB por arquivo e 16 MiB no total. Nomes desconhecidos não têm perfil.

## Limites e compatibilidade

- [Contrato compartilhado](../.agents/skills/security-audit/references/runtime.json) com roteamento, estados, orçamento, profundidade e perguntas. Os dois runtimes leem os mesmos catálogos. Em cada auditoria escolha **um** runtime e mantenha a mesma versão e os mesmos caminhos até concluir.
- O Go implementa o fluxo supervisionado e sequencial, gráficos de relacionamentos declarados e histórico, revisão por etapas, decisões de tratamento e relatórios JSON. O Worker recebe um pacote para revisão manual ou assistida. O executável não aplica mudanças nem interage com alvos.
- O modo Python mantém as simulações distribuídas, as hipóteses e cenários avançados, os adaptadores externos opcionais e os relatórios Markdown. Os estados SQLite e JSON não são intercambiáveis. Não há migração automática.
- O estado Go é uma revisão atômica de até 64 MiB com eventos, evidências, hash e bloqueio exclusivo por diretório. Use um diretório local privado distinto por supervisor. O hash detecta corrupção acidental. Quem controla o arquivo também pode recalculá-lo. Proteja o armazenamento e envie apenas resumos minimizados. São aceitos até 128 ativos e 2.000 itens iniciais, sujeitos aos limites de armazenamento e execução. Esses limites não representam capacidade medida.
- A distribuição da CLI oferece Linux x86-64 e Windows x64. O fluxo de validação usa apenas projetos sintéticos. Não há pacote nativo para macOS ou ARM64. A ferramenta não identifica uma vulnerabilidade automaticamente pela presença de um arquivo.
