#!/usr/bin/env bash
# snmp-printer-01 : simulateur d'imprimante SNMP (snmpsim) rejouant l'enregistrement d'une vraie Brother HL-5370DW.
# À lancer en root depuis un dossier contenant printer.snmprec et snmp.env (COMMUNITY=...).
# snmpsim : la communauté SNMP v2c = nom du fichier .snmprec  →  <COMMUNITY>.snmprec
set -euo pipefail
cd "$(dirname "$0")"
source ./snmp.env
export DEBIAN_FRONTEND=noninteractive

echo "### Paquets : Python venv, snmp (outils de test), ufw"
apt-get install -y -qq python3-venv snmp ufw >/dev/null

echo "### Compte de service dédié et snmpsim dans un venv"
id snmpsim >/dev/null 2>&1 || useradd --system --home /opt/snmpsim --shell /usr/sbin/nologin snmpsim
install -d -o snmpsim -g snmpsim -m 750 /opt/snmpsim /opt/snmpsim/data /var/cache/snmpsim
[ -x /opt/snmpsim/venv/bin/snmpsim-command-responder ] || {
  python3 -m venv /opt/snmpsim/venv
  /opt/snmpsim/venv/bin/pip install -q --disable-pip-version-check snmpsim
}
# snmpsim 1.2.2 importe pysmi sans le déclarer comme dépendance
/opt/snmpsim/venv/bin/pip install -q --disable-pip-version-check pysmi
/opt/snmpsim/venv/bin/pip show snmpsim | grep -E "^(Name|Version)"

echo "### Données : la communauté est le nom du fichier"
rm -f /opt/snmpsim/data/*.snmprec
install -o snmpsim -g snmpsim -m 640 printer.snmprec "/opt/snmpsim/data/$COMMUNITY.snmprec"

echo "### Service systemd (port UDP 161, droits minimaux)"
cat > /etc/systemd/system/snmpsim.service <<EOF
[Unit]
Description=Simulateur d'imprimante SNMP (snmpsim) - POC GLPI
After=network-online.target
Wants=network-online.target

[Service]
User=snmpsim
Group=snmpsim
AmbientCapabilities=CAP_NET_BIND_SERVICE
CapabilityBoundingSet=CAP_NET_BIND_SERVICE
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
ReadWritePaths=/var/cache/snmpsim
ExecStart=/opt/snmpsim/venv/bin/snmpsim-command-responder --data-dir=/opt/snmpsim/data --cache-dir=/var/cache/snmpsim --agent-udpv4-endpoint=0.0.0.0:161
Restart=on-failure

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now snmpsim >/dev/null 2>&1
systemctl restart snmpsim
sleep 4
systemctl is-active snmpsim

echo "### Pare-feu : SNMP uniquement depuis le réseau du labo"
ufw --force reset >/dev/null
ufw default deny incoming >/dev/null; ufw default allow outgoing >/dev/null
ufw allow 22/tcp >/dev/null
ufw allow from 10.10.10.0/24 to any port 161 proto udp >/dev/null
ufw --force enable >/dev/null
ufw status | grep -E "161|22"

echo "### Test local"
snmpget -v2c -c "$COMMUNITY" 127.0.0.1 1.3.6.1.2.1.1.5.0 1.3.6.1.2.1.25.3.2.1.3.1 1.3.6.1.2.1.43.10.2.1.4.1.1
echo -n "Communauté 'public' : "; snmpget -v2c -c public -t 1 -r 0 127.0.0.1 1.3.6.1.2.1.1.5.0 2>&1 | tail -1
