# Uma avaliação local reproduzível

Use o [binário Go para Linux](../docs/go.md) no `PATH` e uma pasta temporária. O experimento cria somente um módulo e dois arquivos sintéticos. A saída fica ao lado do projeto.

```sh
lab="$(mktemp -d)"
mkdir "$lab/app"
printf 'module example.invalid/demo\n' > "$lab/app/go.mod"
printf 'package demo\n' > "$lab/app/demo.go"
printf 'package demo\n' > "$lab/app/demo_test.go"
lauren audit "$lab/app" --state "$lab/state" --audit entrega-42 --format json > "$lab/report.json"
```

O painel chega a 10 de 10 itens processados no modo `deep`. O relatório da versão 1.2.4 registra sete evidências de metadados e nenhum achado confirmado.

| Resultado | Controles | O que foi verificado |
| --- | --- | --- |
| 4 `PASSED` | `code.snapshot`, `dependencies.manifests`, `code.goheaders`, `code.tests` | Material reconhecido, declaração de módulo, cabeçalhos legíveis e presença de arquivo com nome de teste |
| 3 `NEEDS_REVIEW` | `code.disclosure`, `code.owners`, `code.ci` | Os artefatos esperados não apareceram no recorte |
| 3 `NEEDS_REVIEW` | `dependencies.integrity`, `dependencies.versions`, `code.validation` | O inventário é insuficiente para atestar esses controles |

`demo_test.go` contém apenas a declaração de pacote. A presença desse arquivo satisfaz o critério estreito de `code.tests`. Saber se existem testes que exercitam as regras de negócio exige outra evidência.

## Escudo no terminal

Com a mesma pasta temporária, abra uma auditoria em modo texto e com outro ID. O desenho faz parte do executável. Em um terminal interativo, ele aparece em verde e ciano antes do inventário.

```sh
(cd "$lab/app" && lauren audit . --state "$lab/state" --audit painel-demo)
```

```text
       ▄█▄         LAUREN  //  SECURITY AUDIT
   ▄▄██▀ ▀██▄▄     ───────────────────────────
 ██▀         ▀██   versão   v1.2.4
 ██   ██      ██   motor    Go
 ██   ██      ██   modo     nova auditoria
 ▀█▄  ██████ ▄█▀
   ▀█▄     ▄█▀     escopo   projeto local
     ▀█▄ ▄█▀       acesso   somente leitura
       ▀█▀
```

Use `NO_COLOR=1` para ver a versão monocromática acima. Com `--resume`, o modo muda para `retomada`. Use `--no-banner` para ocultar o desenho e manter o painel de progresso. O primeiro exemplo usa `--format json` e omite o escudo automaticamente.

## Retomar e conferir

```sh
lauren audit "$lab/app" --state "$lab/state" --audit entrega-42 --resume --format json > "$lab/after.json"
cmp "$lab/report.json" "$lab/after.json"
lauren report --project "$lab/app" --state "$lab/state" --audit entrega-42
```

O `cmp` termina sem saída quando os relatórios são idênticos. Para simular outra entrega, crie um arquivo `SECURITY.md` com conteúdo fictício na raiz de `app` e execute o primeiro comando com outro ID. O controle `code.disclosure` passa a registrar a presença do documento. A versão anterior permanece consultável com `report`.

## Windows PowerShell

Use o [ZIP para Windows](../docs/go.md#windows-x64). Abra o PowerShell na pasta que contém `lauren.exe`. Este exemplo cria os mesmos três arquivos de teste e mantém o histórico fora do projeto. O primeiro comando de auditoria mostra o escudo no terminal interativo. O segundo recupera o relatório em JSON.

```powershell
$lauren = (Resolve-Path .\lauren.exe).Path
$lab = Join-Path $env:TEMP ("lauren-" + [guid]::NewGuid())
$app = New-Item -ItemType Directory -Path "$lab\app" -Force
Set-Content "$app\go.mod" 'module example.invalid/demo' -Encoding ascii
Set-Content "$app\demo.go" 'package demo' -Encoding ascii
Set-Content "$app\demo_test.go" 'package demo' -Encoding ascii
& $lauren audit $app.FullName --state "$lab\state" --audit entrega-42
& $lauren audit $app.FullName --state "$lab\state" --audit entrega-42 --resume --format json |
    ConvertFrom-Json | Select-Object processed,total,counts
```

Espere 10 itens processados, com 4 aprovados e 6 para revisão. O desenho fica fora do JSON.
