#!/usr/bin/env bash
# Install from this checkout into a clean project. Never modify the user's agent folders.
set -euo pipefail
source_root="$(cd "$(dirname "$0")/.." && pwd -P)"
sandbox="$(mktemp -d)"
trap 'rm -rf -- "$sandbox"' EXIT
export HOME="$sandbox/home" XDG_CONFIG_HOME="$sandbox/config"
export NPM_CONFIG_IGNORE_SCRIPTS=true NPM_CONFIG_FUND=false NPM_CONFIG_AUDIT=false
mkdir -p "$HOME" "$sandbox/consumer"
cd "$sandbox/consumer"
npx --yes skills@1.12.2 add "$source_root" --skill security-audit --skill secure-code \
  --agent codex --project --copy --yes --no-telemetry
diff -qr "$source_root/.agents/skills" .agents/skills
python3 -B .agents/skills/security-audit/tests/demo.py > "$sandbox/result.json"
python3 -B - "$sandbox/result.json" <<'PY'
import json
import sys
from pathlib import Path

result = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
if not (result["environment"] == "synthetic" and len(result["checks"]) == 5
        and len(result["evidence"]) == 7 and result["dashboard"]["state"] == "closed"
        and result["dashboard"]["remediation"] == {result["finding_id"]: "VERIFIED"}):
    raise SystemExit("Installed demo failed its acceptance criteria")
print("Both skills match the source. The installed demo verified the fix.")
PY
