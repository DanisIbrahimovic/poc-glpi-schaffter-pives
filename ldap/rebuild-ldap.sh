#!/usr/bin/env bash
# (Re)construit entièrement l'annuaire OpenLDAP de SRV-LIN1-01. À exécuter en root sur srv-lin1-01,
# depuis un dossier contenant : les LDIF de ldap/, tls/{ca.crt,srv-lin1-01.crt,srv-lin1-01.key}
# et secrets.env (LDAP_ADMIN_PW, GLPI_BIND_PW) + user-passwords.txt (uid<TAB>motdepasse).
# Lancé depuis l'hôte par ldap/deploy-ldap.sh. ATTENTION : efface la base existante.
set -euo pipefail
cd "$(dirname "$0")"
source ./secrets.env
BASE="dc=schaffter,dc=lan"
ADMIN="cn=admin,$BASE"
export DEBIAN_FRONTEND=noninteractive
umask 077

echo "### 1. Installation de slapd (base $BASE)"
debconf-set-selections <<EOF
slapd slapd/no_configuration boolean false
slapd slapd/domain string schaffter.lan
slapd shared/organization string Schaffter Pives
slapd slapd/password1 password $LDAP_ADMIN_PW
slapd slapd/password2 password $LDAP_ADMIN_PW
slapd slapd/purge_database boolean true
slapd slapd/move_old_database boolean true
EOF
apt-get update -qq
apt-get install -y -qq slapd ldap-utils ufw >/dev/null
dpkg-reconfigure -f noninteractive slapd   # repart d'une base vide
# effacer le mot de passe admin de la base debconf
echo "slapd slapd/password1 password" | debconf-set-selections
echo "slapd slapd/password2 password" | debconf-set-selections

echo "### 2. Certificats TLS"
install -d -m 755 /etc/ldap/tls
install -m 644 tls/ca.crt tls/srv-lin1-01.crt /etc/ldap/tls/
install -m 640 -o root -g openldap tls/srv-lin1-01.key /etc/ldap/tls/
cat > /etc/ldap/ldap.conf <<EOF
BASE    $BASE
URI     ldap://srv-lin1-01.schaffter.lan
TLS_CACERT /etc/ldap/tls/ca.crt
TLS_REQCERT demand
EOF

echo "### 3. Configuration cn=config (modules, overlays, TLS, ACL)"
for f in 01-modules.ldif 02-overlays.ldif 03-tls.ldif 04-acl.ldif; do
  echo "--- $f"; ldapmodify -Q -Y EXTERNAL -H ldapi:/// -f "$f"
done

echo "### 4. Données (structure, compte de service, utilisateurs, groupes)"
printf '%s' "$LDAP_ADMIN_PW" > .adminpw
for f in 10-structure.ldif 20-services.ldif 30-users.ldif 40-groups.ldif; do
  echo "--- $f"; ldapadd -x -H ldapi:/// -D "$ADMIN" -y .adminpw -f "$f" | grep -c '^adding' | sed 's/$/ entrées/'
done

echo "### 5. Mots de passe (ldappasswd, hachés {SSHA} par slapd)"
printf '%s' "$GLPI_BIND_PW" > .newpw
ldappasswd -x -H ldapi:/// -D "$ADMIN" -y .adminpw -T .newpw "cn=glpi-bind,ou=services,$BASE"
n=0
while IFS=$'\t' read -r uid pw; do
  [ -z "$uid" ] && continue
  printf '%s' "$pw" > .newpw
  ldappasswd -x -H ldapi:/// -D "$ADMIN" -y .adminpw -T .newpw "uid=$uid,ou=users,$BASE"
  n=$((n+1))
done < user-passwords.txt
echo "$n mots de passe utilisateurs posés"
shred -u .newpw .adminpw

echo "### 6. Authentification simple uniquement sur canal chiffré"
ldapmodify -Q -Y EXTERNAL -H ldapi:/// -f 05-require-tls.ldif

echo "### 7. Pare-feu ufw (SSH + LDAP depuis le réseau du labo)"
ufw --force reset >/dev/null
ufw default deny incoming >/dev/null
ufw default allow outgoing >/dev/null
ufw allow 22/tcp >/dev/null
ufw allow from 10.10.10.0/24 to any port 389 proto tcp >/dev/null
ufw --force enable >/dev/null
ufw status verbose

systemctl restart slapd
echo "### Annuaire reconstruit"
