#!/usr/bin/env bash
# PKI du labo POC GLPI : CA "Schaffter Pives Lab CA" + certificats serveurs.
# - Clés privées -> secrets/pki/ (jamais versionnées)
# - Certificats publics -> infra/pki/
# Usage : infra/pki/make-pki.sh            (crée la CA si absente + tous les certificats manquants)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
PUB="infra/pki"
KEYS="secrets/pki"
mkdir -p "$PUB" "$KEYS"
export MSYS_NO_PATHCONV=1   # Git Bash : ne pas convertir "/CN=..." en chemin Windows

if [ ! -f "$KEYS/ca.key" ]; then
  openssl genrsa -out "$KEYS/ca.key" 4096
  openssl req -x509 -new -key "$KEYS/ca.key" -sha256 -days 3650 \
    -subj "/C=CH/O=Schaffter Pives/OU=Informatique/CN=Schaffter Pives Lab CA" \
    -addext "basicConstraints=critical,CA:TRUE" \
    -addext "keyUsage=critical,keyCertSign,cRLSign" \
    -out "$PUB/ca.crt"
  echo "CA créée"
fi

# nom  ip
while read -r NAME IP; do
  [ -z "$NAME" ] && continue
  [ -f "$PUB/$NAME.crt" ] && continue
  FQDN="$NAME.schaffter.lan"
  openssl genrsa -out "$KEYS/$NAME.key" 2048
  openssl req -new -key "$KEYS/$NAME.key" \
    -subj "/C=CH/O=Schaffter Pives/OU=Informatique/CN=$FQDN" -out "$KEYS/$NAME.csr"
  cat > "$KEYS/$NAME.ext" <<EOF
basicConstraints=CA:FALSE
keyUsage=critical,digitalSignature,keyEncipherment
extendedKeyUsage=serverAuth
subjectAltName=DNS:$FQDN,DNS:$NAME,IP:$IP
EOF
  openssl x509 -req -in "$KEYS/$NAME.csr" -CA "$PUB/ca.crt" -CAkey "$KEYS/ca.key" \
    -CAcreateserial -days 825 -sha256 -extfile "$KEYS/$NAME.ext" -out "$PUB/$NAME.crt"
  rm -f "$KEYS/$NAME.csr" "$KEYS/$NAME.ext"
  echo "Certificat créé : $FQDN"
done <<EOF
srv-lin1-01 10.10.10.11
srv-gsi-01 10.10.10.20
EOF
