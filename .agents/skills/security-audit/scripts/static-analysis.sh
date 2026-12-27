#!/usr/bin/env bash
# O Engine valida o escopo e a atribuição antes de acionar o adaptador Semgrep.
set -euo pipefail
if [[ $# -eq 0 || ${1:-} == --help ]]; then
    echo "Uso: $0 --project RAIZ --state DIRETORIO_PRIVADO --audit ID --task ID --worker NOME"
    exit 0
fi
if ! command -v python3 >/dev/null 2>&1; then
    echo "Python 3.10+ é necessário para o Engine." >&2
    exit 2
fi
script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
exec python3 -B -E -s "$script_dir/engine.py" scan "$@" --adapter static-analysis
