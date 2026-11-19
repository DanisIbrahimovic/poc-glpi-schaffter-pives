#!/bin/sh
# Post-installation Debian - POC GLPI Schaffter Pives
# Exécuté par le preseed (late_command) dans le système installé (in-target).
# Lit le nom et l'IP de la VM dans la config VMware (guestinfo.poc.*).
set -u
LOG=/root/postinstall.log
exec >>"$LOG" 2>&1
echo "=== postinstall $(date -Is) ==="

DOMAIN=schaffter.lan
GW=10.10.10.2
DNS=10.10.10.2
ADMIN_USER="__ADMIN_USER__"
SSH_PUBKEY="__SSH_PUBKEY__"

get() { vmware-rpctool "info-get guestinfo.poc.$1" 2>/dev/null || true; }
HN=$(get hostname)
IP=$(get ip)
echo "guestinfo: hostname='$HN' ip='$IP'"

# --- Nom d'hôte et /etc/hosts
if [ -n "$HN" ]; then
  echo "$HN" > /etc/hostname
fi
cat > /etc/hosts <<EOF
127.0.0.1   localhost
10.10.10.11 srv-lin1-01.$DOMAIN srv-lin1-01
10.10.10.20 srv-gsi-01.$DOMAIN srv-gsi-01
10.10.10.31 deb-client-01.$DOMAIN deb-client-01
10.10.10.41 win-client-01.$DOMAIN win-client-01
10.10.10.51 snmp-printer-01.$DOMAIN snmp-printer-01

::1     localhost ip6-localhost ip6-loopback
ff02::1 ip6-allnodes
ff02::2 ip6-allrouters
EOF

# --- IP fixe (ifupdown)
if [ -n "$IP" ]; then
  IFACE=$(awk '/^iface .* inet dhcp/ {print $2; exit}' /etc/network/interfaces)
  [ -z "$IFACE" ] && IFACE=$(ls /sys/class/net | grep -v '^lo$' | head -n1)
  echo "interface: $IFACE"
  cat > /etc/network/interfaces <<EOF
# Généré par postinstall.sh (POC GLPI)
source /etc/network/interfaces.d/*

auto lo
iface lo inet loopback

allow-hotplug $IFACE
iface $IFACE inet static
    address $IP/24
    gateway $GW
EOF
  cat > /etc/resolv.conf <<EOF
search $DOMAIN
nameserver $DNS
EOF
fi

# --- SSH : clé uniquement, pas de root
HOME_DIR=$(getent passwd "$ADMIN_USER" | cut -d: -f6)
if [ -n "$HOME_DIR" ]; then
  install -d -m 700 -o "$ADMIN_USER" -g "$ADMIN_USER" "$HOME_DIR/.ssh"
  echo "$SSH_PUBKEY" > "$HOME_DIR/.ssh/authorized_keys"
  chown "$ADMIN_USER:$ADMIN_USER" "$HOME_DIR/.ssh/authorized_keys"
  chmod 600 "$HOME_DIR/.ssh/authorized_keys"
fi
cat > /etc/ssh/sshd_config.d/10-poc-hardening.conf <<EOF
# Durcissement SSH - POC GLPI
PermitRootLogin no
PubkeyAuthentication yes
PasswordAuthentication no
KbdInteractiveAuthentication no
X11Forwarding no
EOF

# --- Mises à jour de sécurité automatiques
cat > /etc/apt/apt.conf.d/20auto-upgrades <<EOF
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";
EOF

echo "=== postinstall terminé ==="
