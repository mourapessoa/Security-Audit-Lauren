#!/usr/bin/env bash
# Install from this checkout into a clean project. Never modify the user's agent folders.
set -euo pipefail
source_root="$(cd "$(dirname "$0")/.." && pwd -P)"
sandbox="$(mktemp -d)"
trap 'rm -rf -- "$sandbox"' EXIT
export HOME="$sandbox/home" XDG_CONFIG_HOME="$sandbox/config" NPM_CONFIG_CACHE="$sandbox/npm"
unset CLAUDE_CONFIG_DIR CODEX_HOME CURSOR_CONFIG_DIR
export NPM_CONFIG_IGNORE_SCRIPTS=true NPM_CONFIG_FUND=false NPM_CONFIG_AUDIT=false
mkdir -p "$HOME" "$sandbox/consumer"
cd "$sandbox/consumer"
npx --yes skills@1.12.2 add "$source_root" --skill security-audit --skill secure-code \
  --agent codex --project --copy --yes --no-telemetry
diff -qr "$source_root/.agents/skills" .agents/skills
# Repeat in isolated personal profiles. A global installation must not write to the app.
for target in claude-code cursor codex; do
  (
    export HOME="$sandbox/$target/home" XDG_CONFIG_HOME="$sandbox/$target/config"
    mkdir -p "$HOME" "$sandbox/$target/app"
    cd "$sandbox/$target/app"
    npx --yes skills@1.12.2 add "$source_root" --skill security-audit --skill secure-code \
      --agent "$target" --global --copy --yes --no-telemetry
    folder="$HOME/.agents/skills"
    if [[ "$target" == claude-code ]]; then folder="$HOME/.claude/skills"; fi
    diff -qr "$source_root/.agents/skills" "$folder"
    test -z "$(ls -A)"
    python3 -B "$folder/security-audit/tests/demo.py" > "$sandbox/$target/result.json"
  )
done
python3 -B .agents/skills/security-audit/tests/demo.py > "$sandbox/result.json"
python3 -B - "$sandbox/result.json" <<'PY'
import json
import sys
from pathlib import Path

root = Path(sys.argv[1]).parent
for target in (".", "claude-code", "cursor", "codex"):
    result = json.loads((root / target / "result.json").read_text(encoding="utf-8"))
    if not (result["environment"] == "synthetic" and len(result["checks"]) == 5
            and len(result["evidence"]) == 7 and result["dashboard"]["state"] == "closed"
            and result["dashboard"]["remediation"] == {result["finding_id"]: "VERIFIED"}):
        raise SystemExit(f"Installed demo failed for {target}")
    print("Verified installed demo:", target)
print("Both skills match the source. The installed demo verified the fix.")
PY
