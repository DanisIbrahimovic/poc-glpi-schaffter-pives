#!/usr/bin/env bash
# Depuis l'hôte : prépare un dossier temporaire (LDIF + certificats + secrets) et lance
# rebuild-ldap.sh en root sur srv-lin1-01. Le dossier local et distant est effacé à la fin.
# Usage : bash ldap/deploy-ldap.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="${PY:-/c/Users/$USERNAME/AppData/Local/Programs/Python/Python312/python.exe}"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
cp "$ROOT"/ldap/*.ldif "$ROOT/ldap/rebuild-ldap.sh" "$STAGE/"
mkdir "$STAGE/tls"
cp "$ROOT/infra/pki/ca.crt" "$ROOT/infra/pki/srv-lin1-01.crt" "$ROOT/secrets/pki/srv-lin1-01.key" "$STAGE/tls/"
"$PY" -I - "$(cygpath -w "$ROOT/secrets/secrets.json")" "$(cygpath -w "$STAGE")" <<'EOF'
import json, sys, os
s = json.load(open(sys.argv[1], encoding="utf-8-sig"))["ldap"]
d = sys.argv[2]
with open(os.path.join(d, "secrets.env"), "w", newline="\n") as f:
    f.write(f"LDAP_ADMIN_PW='{s['admin_password']}'\nGLPI_BIND_PW='{s['glpi_bind_password']}'\n")
with open(os.path.join(d, "user-passwords.txt"), "w", newline="\n") as f:
    for uid, pw in s["users"].items():
        f.write(f"{uid}\t{pw}\n")
EOF
bash "$ROOT/infra/remote-sudo.sh" 10.10.10.11 "$STAGE" rebuild-ldap.sh
