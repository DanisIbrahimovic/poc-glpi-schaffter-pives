#!/usr/bin/env bash
# Tests de l'annuaire depuis SRV-GSI-01 (lancé par ldap/test-ldap-from-gsi.sh, en root).
# Fichiers attendus dans le dossier : bind.pw (glpi-bind), user.pw (julien.favre).
set -uo pipefail
cd "$(dirname "$0")"
chmod 600 ./*.pw
export DEBIAN_FRONTEND=noninteractive
command -v ldapsearch >/dev/null || apt-get install -y -qq ldap-utils >/dev/null
H=ldap://srv-lin1-01.schaffter.lan
B=dc=schaffter,dc=lan
BIND=cn=glpi-bind,ou=services,$B
ok() { echo "  [OK] $*"; }; ko() { echo "  [ÉCHEC] $*"; }

echo "1. StartTLS + glpi-bind : fiche de resp.info et ses groupes (memberOf)"
ldapsearch -LLL -ZZ -H $H -D "$BIND" -y bind.pw -b ou=users,$B "(uid=resp.info)" uid cn mail telephoneNumber memberOf

echo "2. Nombre d'utilisateurs et de groupes visibles par glpi-bind"
echo "  utilisateurs : $(ldapsearch -LLL -ZZ -H $H -D "$BIND" -y bind.pw -b ou=users,$B '(objectClass=inetOrgPerson)' dn | grep -c '^dn:')"
echo "  groupes      : $(ldapsearch -LLL -ZZ -H $H -D "$BIND" -y bind.pw -b ou=groups,$B '(objectClass=groupOfNames)' dn | grep -c '^dn:')"

echo "3. Sans chiffrement : le bind de glpi-bind doit être refusé"
if ldapsearch -LLL -x -H $H -D "$BIND" -y bind.pw -b $B -s base dn >/dev/null 2>err.txt; then ko "bind en clair accepté"; else ok "refusé : $(grep -o 'Confidentiality required.*\|additional info.*' err.txt | head -1)"; fi

echo "4. glpi-bind ne peut pas lire les mots de passe"
n=$(ldapsearch -LLL -ZZ -H $H -D "$BIND" -y bind.pw -b ou=users,$B '(uid=*)' userPassword | grep -c '^userPassword')
[ "$n" = 0 ] && ok "aucun userPassword renvoyé" || ko "$n mots de passe lisibles"

echo "5. glpi-bind ne voit rien d'autre que ou=users et ou=groups (ou=services)"
n=$(ldapsearch -LLL -ZZ -H $H -D "$BIND" -y bind.pw -b ou=services,$B '(objectClass=*)' dn 2>/dev/null | grep -c '^dn:')
echo "  entrées visibles dans ou=services : $n (seulement sa propre fiche attendue)"

echo "6. Anonyme : aucune donnée"
n=$(ldapsearch -LLL -ZZ -x -H $H -b $B '(objectClass=*)' dn 2>/dev/null | grep -c '^dn:')
[ "$n" = 0 ] && ok "0 entrée en anonyme" || ko "$n entrées visibles en anonyme"

echo "7. Authentification d'un utilisateur (julien.favre) en StartTLS"
ldapwhoami -ZZ -H $H -D uid=julien.favre,ou=users,$B -y user.pw && ok "bind utilisateur réussi"

echo "8. Certificat présenté par le serveur"
echo | openssl s_client -starttls ldap -connect srv-lin1-01.schaffter.lan:389 -verify_return_error 2>/dev/null | grep -E "subject=|issuer=|Verify return code"
