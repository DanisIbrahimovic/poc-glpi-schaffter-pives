#!/usr/bin/env bash
# Depuis l'hôte : prépare un dossier temporaire (scripts, conf, certificats, secrets) et lance
# install-glpi.sh <phase> en root sur srv-gsi-01. Le dossier temporaire est effacé à la fin.
# Usage : bash glpi/deploy-glpi.sh <phase> [script]
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="${PY:-/c/Users/$USERNAME/AppData/Local/Programs/Python/Python312/python.exe}"
PHASE="${1:-all}"; SCRIPT="${2:-install-glpi.sh}"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
cp "$ROOT"/glpi/*.sh "$STAGE/"
cp -r "$ROOT/glpi/conf" "$STAGE/"
mkdir "$STAGE/tls"
cp "$ROOT/infra/pki/ca.crt" "$ROOT/infra/pki/srv-gsi-01.crt" "$ROOT/secrets/pki/srv-gsi-01.key" "$STAGE/tls/"
"$PY" -I - "$(cygpath -w "$ROOT/secrets/secrets.json")" "$(cygpath -w "$STAGE/secrets.env")" <<'EOF'
import json, sys, shlex
s = json.load(open(sys.argv[1], encoding="utf-8-sig"))
g = s["glpi"]; l = s["ldap"]
env = {
    "ADMIN_USER": s["admin_user"],
    "GLPI_DB_PW": g["db_password"],
    "GLPI_SUPERADMIN": g["superadmin"],
    "LDAP_BIND_PW": l["glpi_bind_password"],
    "API_USER_TOKEN": g["api_user_token"],
}
for u, pw in g["accounts"].items():
    env["PW_" + u.upper().replace("-", "_")] = pw
with open(sys.argv[2], "w", newline="\n") as f:
    for k, v in env.items():
        f.write(f"{k}={shlex.quote(v)}\n")
EOF
bash "$ROOT/infra/remote-sudo.sh" 10.10.10.20 "$STAGE" "$SCRIPT" "$PHASE"
