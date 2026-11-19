#!/usr/bin/env bash
# Depuis l'hôte : installe GLPI Agent sur une VM Debian.  Usage : bash glpi/agent/deploy-agent-linux.sh <ip> <TAG> [network]
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
PY="${PY:-/c/Users/$USERNAME/AppData/Local/Programs/Python/Python312/python.exe}"
STAGE="$(mktemp -d)"; trap 'rm -rf "$STAGE"' EXIT
cp "$ROOT/glpi/agent/install-agent-linux.sh" "$ROOT/infra/pki/ca.crt" "$STAGE/"
"$PY" -I - "$(cygpath -w "$ROOT/secrets/secrets.json")" "$(cygpath -w "$STAGE/agent.env")" <<'PYEOF'
import json, sys, shlex
g = json.load(open(sys.argv[1], encoding="utf-8-sig"))["glpi"]
open(sys.argv[2], "w", newline="\n").write(f"AGENT_USER={shlex.quote(g['agent_user'])}\nAGENT_PASSWORD={shlex.quote(g['agent_password'])}\n")
PYEOF
bash "$ROOT/infra/remote-sudo.sh" "$1" "$STAGE" install-agent-linux.sh "$2" "${3:-}"
