#!/usr/bin/env bash
# Depuis l'hôte : lance ldap/test-ldap.sh sur srv-gsi-01 (mots de passe passés dans des fichiers temporaires).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="${PY:-/c/Users/$USERNAME/AppData/Local/Programs/Python/Python312/python.exe}"
STAGE="$(mktemp -d)"; trap 'rm -rf "$STAGE"' EXIT
cp "$ROOT/ldap/test-ldap.sh" "$STAGE/"
"$PY" -I - "$(cygpath -w "$ROOT/secrets/secrets.json")" "$(cygpath -w "$STAGE")" <<'EOF'
import json, sys, os
l = json.load(open(sys.argv[1], encoding="utf-8-sig"))["ldap"]
open(os.path.join(sys.argv[2], "bind.pw"), "w", newline="").write(l["glpi_bind_password"])
open(os.path.join(sys.argv[2], "user.pw"), "w", newline="").write(l["users"]["julien.favre"])
EOF
bash "$ROOT/infra/remote-sudo.sh" 10.10.10.20 "$STAGE" test-ldap.sh
