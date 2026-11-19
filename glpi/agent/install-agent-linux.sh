#!/usr/bin/env bash
# Installation de GLPI Agent (paquets .deb officiels) sur une machine Debian du POC, en service systemd.
# Usage (root) : install-agent-linux.sh <TAG> [network]
#   TAG     : tag d'agent, utilisé par les règles d'import pour placer la machine dans la bonne entité
#   network : installe aussi le module découverte/inventaire réseau (srv-gsi-01 uniquement)
# Le dossier doit contenir ca.crt (CA du labo) et agent.env (AGENT_USER, AGENT_PASSWORD : authentification HTTP
# Basic exigée par GLPI, Administration > Inventaire).
set -euo pipefail
cd "$(dirname "$0")"
TAG="${1:?tag manquant}"; NET="${2:-}"
V=1.21
source ./agent.env
URL="https://github.com/glpi-project/glpi-agent/releases/download/$V"
export DEBIAN_FRONTEND=noninteractive

echo "### CA du labo dans le magasin système"
install -m 644 ca.crt /usr/local/share/ca-certificates/schaffter-lab-ca.crt
update-ca-certificates >/dev/null 2>&1

echo "### Téléchargement GLPI Agent $V + vérification SHA-256"
mkdir -p /tmp/glpi-agent && cd /tmp/glpi-agent
FILES="glpi-agent_${V}-1_all.deb"
[ "$NET" = network ] && FILES="$FILES glpi-agent-task-network_${V}-1_all.deb"
curl -fsSLO "$URL/glpi-agent-$V.sha256"
for f in $FILES; do curl -fsSLO "$URL/$f"; grep " $f\$" "glpi-agent-$V.sha256" | sha256sum -c -; done

echo "### Installation des paquets"
cd /tmp/glpi-agent
apt-get install -y -qq ./*.deb >/dev/null
cd / && rm -rf /tmp/glpi-agent

echo "### Configuration (/etc/glpi-agent/conf.d/00-poc.cfg)"
cat > /etc/glpi-agent/conf.d/00-poc.cfg <<EOF
# POC GLPI Schaffter Pives
server = https://srv-gsi-01.schaffter.lan/
tag = $TAG
ca-cert-file = /usr/local/share/ca-certificates/schaffter-lab-ca.crt
# Authentification exigée par le serveur GLPI
user = $AGENT_USER
password = $AGENT_PASSWORD
# Le serveur GLPI peut déclencher un inventaire (bouton « Forcer un inventaire » de la fiche agent)
httpd-trust = 127.0.0.1/32,10.10.10.20/32
delaytime = 3600
EOF

chmod 600 /etc/glpi-agent/conf.d/00-poc.cfg
systemctl enable --now glpi-agent >/dev/null 2>&1
systemctl restart glpi-agent
sleep 2
systemctl is-active glpi-agent
glpi-agent --version

echo "### Premier inventaire"
glpi-agent --force --logger=stderr 2>&1 | tail -6
