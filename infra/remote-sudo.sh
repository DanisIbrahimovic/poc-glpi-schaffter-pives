#!/usr/bin/env bash
# Exécute un script en root (sudo) sur une VM du POC, avec un dossier de travail copié par scp.
# Usage : infra/remote-sudo.sh <ip|nom> <dossier_local> <script_dans_le_dossier> [args...]
# - Le mot de passe sudo est lu dans secrets/secrets.json et passé par stdin (jamais en argument).
# - Le dossier distant (/tmp/poc-run.*) est supprimé à la fin, y compris les secrets copiés.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
HOST="$1"; DIR="$2"; SCRIPT="$3"; shift 3
KEY="/c/Users/$USERNAME/.ssh/poc-glpi_ed25519"
PY="${PY:-/c/Users/$USERNAME/AppData/Local/Programs/Python/Python312/python.exe}"
SECRETS_WIN="$(cygpath -w "$ROOT/secrets/secrets.json")"
read -r USER_ PW < <("$PY" -I -c "import json,sys;s=json.load(open(sys.argv[1],encoding='utf-8-sig'));print(s['admin_user'],s['admin_password'])" "$SECRETS_WIN")
PW="$(printf %s "$PW" | tr -d "")"   # Python sous Windows termine ses lignes par CRLF
SSH=(ssh -i "$KEY" -o UserKnownHostsFile=/c/Users/$USERNAME/.ssh/known_hosts -o BatchMode=yes -o StrictHostKeyChecking=accept-new)
REMOTE=$("${SSH[@]}" "$USER_@$HOST" 'mktemp -d /tmp/poc-run.XXXXXX')
scp -q -i "$KEY" -o UserKnownHostsFile=/c/Users/$USERNAME/.ssh/known_hosts -r "$DIR"/. "$USER_@$HOST:$REMOTE/"
set +e
printf '%s\n' "$PW" | "${SSH[@]}" "$USER_@$HOST" "cd $REMOTE && sudo -S -p '' bash ./$SCRIPT $*"
RC=$?
set -e
printf '%s\n' "$PW" | "${SSH[@]}" "$USER_@$HOST" "sudo -S -p '' rm -rf $REMOTE" || true
exit $RC
