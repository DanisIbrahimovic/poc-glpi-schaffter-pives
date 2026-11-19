#!/usr/bin/env bash
# Installation de GLPI sur SRV-GSI-01 (Debian 13, Apache + PHP-FPM 8.4 + MariaDB).
# À exécuter en root sur srv-gsi-01 depuis un dossier contenant : secrets.env, tls/{ca.crt,
# srv-gsi-01.crt,srv-gsi-01.key} et les fichiers de conf de glpi/conf/. Lancé par glpi/deploy-glpi.sh.
# Usage : install-glpi.sh <phase>   phases : system | glpi | harden | backup | all
set -euo pipefail
cd "$(dirname "$0")"
source ./secrets.env
export DEBIAN_FRONTEND=noninteractive
GLPI_VERSION=12.0.2
GLPI_URL="https://github.com/glpi-project/glpi/releases/download/$GLPI_VERSION/glpi-$GLPI_VERSION.tgz"
WEB=/var/www/glpi              # code (propriété root, lecture seule pour www-data)
CONF=/etc/glpi                 # GLPI_CONFIG_DIR
VAR=/var/lib/glpi              # GLPI_VAR_DIR (documents, sessions, cache…)
LOG=/var/log/glpi              # GLPI_LOG_DIR
PHPV=8.4
CONSOLE="sudo -u www-data php $WEB/bin/console"

phase_system() {
  echo "### Paquets : Apache, PHP-FPM $PHPV + extensions GLPI (dont php-ldap), MariaDB"
  apt-get update -qq
  apt-get install -y -qq apache2 mariadb-server ufw bzip2 curl cron \
    php$PHPV-fpm php$PHPV-cli php$PHPV-mysql php$PHPV-ldap php$PHPV-curl php$PHPV-gd \
    php$PHPV-intl php$PHPV-xml php$PHPV-zip php$PHPV-bz2 php$PHPV-mbstring php$PHPV-bcmath \
    php$PHPV-opcache php$PHPV-apcu php$PHPV-snmp >/dev/null
  php -m | grep -E '^(ldap|mysqli|intl|gd|curl|zip|bz2|sodium|opcache|apcu)$' | tr '\n' ' '; echo

  echo "### MariaDB : équivalent de mariadb-secure-installation + base glpi"
  mariadb <<SQL
DELETE FROM mysql.global_priv WHERE User='';
DELETE FROM mysql.global_priv WHERE User='root' AND Host NOT IN ('localhost','127.0.0.1','::1');
DROP DATABASE IF EXISTS test;
DELETE FROM mysql.db WHERE Db='test' OR Db='test\\_%';
CREATE DATABASE IF NOT EXISTS glpi CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'glpi'@'localhost' IDENTIFIED BY '$GLPI_DB_PW';
ALTER USER 'glpi'@'localhost' IDENTIFIED BY '$GLPI_DB_PW';
GRANT ALL PRIVILEGES ON glpi.* TO 'glpi'@'localhost';
FLUSH PRIVILEGES;
SQL
  # MariaDB n'écoute que localement (Debian : bind-address = 127.0.0.1)
  grep -R "^bind-address" /etc/mysql/mariadb.conf.d/50-server.cnf
  echo "### Fuseaux horaires MariaDB + droit SELECT sur mysql.time_zone_name"
  mariadb-tzinfo-to-sql /usr/share/zoneinfo 2>/dev/null | mariadb mysql
  mariadb -e "GRANT SELECT ON mysql.time_zone_name TO 'glpi'@'localhost'; FLUSH PRIVILEGES;"

  echo "### PHP : réglages GLPI + sessions sécurisées"
  install -m 644 conf/99-glpi.ini /etc/php/$PHPV/fpm/conf.d/99-glpi.ini
  install -m 644 conf/99-glpi.ini /etc/php/$PHPV/cli/conf.d/99-glpi.ini
  systemctl restart php$PHPV-fpm

  echo "### Certificat HTTPS (CA du labo)"
  install -d -m 755 /etc/ssl/glpi
  install -m 644 tls/srv-gsi-01.crt tls/ca.crt /etc/ssl/glpi/
  install -m 640 -o root -g ssl-cert tls/srv-gsi-01.key /etc/ssl/glpi/
  install -m 644 tls/ca.crt /usr/local/share/ca-certificates/schaffter-lab-ca.crt
  update-ca-certificates >/dev/null

  echo "### Apache : vhost GLPI (DocumentRoot = glpi/public), HTTPS, redirection, en-têtes"
  a2enmod -q ssl rewrite headers proxy_fcgi setenvif >/dev/null
  a2enconf -q php$PHPV-fpm >/dev/null
  install -m 644 conf/glpi.conf /etc/apache2/sites-available/glpi.conf
  # Préfixe zz- : chargé APRÈS security.conf de Debian, sinon "ServerTokens OS" l'emporte
  a2disconf -q security-hardening >/dev/null 2>&1 || true
  rm -f /etc/apache2/conf-available/security-hardening.conf
  install -m 644 conf/zz-security-hardening.conf /etc/apache2/conf-available/zz-security-hardening.conf
  a2enconf -q zz-security-hardening >/dev/null
  a2dissite -q 000-default >/dev/null || true
  a2ensite -q glpi >/dev/null
  apache2ctl configtest
  systemctl reload apache2

  echo "### Pare-feu ufw : 22, 80, 443"
  ufw --force reset >/dev/null
  ufw default deny incoming >/dev/null; ufw default allow outgoing >/dev/null
  ufw allow 22/tcp >/dev/null; ufw allow 80/tcp >/dev/null; ufw allow 443/tcp >/dev/null
  ufw --force enable >/dev/null
  ufw status

  echo "### SSH : mot de passe autorisé pour le compte d'admin uniquement (exigence du POC), root interdit"
  cat > /etc/ssh/sshd_config.d/20-poc-glpi.conf <<EOF
# POC : l'évaluateur se connecte en SSH avec le mot de passe du compte d'administration.
Match User $ADMIN_USER
    PasswordAuthentication yes
EOF
  sshd -t && systemctl reload ssh
}

phase_glpi() {
  echo "### Téléchargement GLPI $GLPI_VERSION"
  if [ ! -d "$WEB" ]; then
    curl -fsSL -o /tmp/glpi.tgz "$GLPI_URL"
    sha256sum /tmp/glpi.tgz
    tar -xzf /tmp/glpi.tgz -C /var/www/
    rm /tmp/glpi.tgz
  fi
  echo "### Répertoires hors de l'arborescence web (config, files, marketplace, logs)"
  install -d -m 750 -o www-data -g www-data "$CONF" "$VAR" "$LOG"
  if [ -d "$WEB/files" ]; then cp -a "$WEB/files/." "$VAR/"; rm -rf "$WEB/files"; fi
  install -d -m 750 -o www-data -g www-data "$VAR/marketplace"
  rm -rf "$WEB/config"
  cat > "$WEB/inc/downstream.php" <<'EOF'
<?php
// Emplacements hors de l'arborescence web (POC GLPI Schaffter Pives)
define('GLPI_CONFIG_DIR', '/etc/glpi/');
if (file_exists(GLPI_CONFIG_DIR . '/local_define.php')) {
    require_once GLPI_CONFIG_DIR . '/local_define.php';
}
EOF
  cat > "$CONF/local_define.php" <<'EOF'
<?php
define('GLPI_VAR_DIR', '/var/lib/glpi');
define('GLPI_LOG_DIR', '/var/log/glpi');
define('GLPI_MARKETPLACE_DIR', '/var/lib/glpi/marketplace');
EOF
  chown -R root:root "$WEB"
  chown -R www-data:www-data "$VAR" "$LOG"
  chown www-data:www-data "$CONF" "$CONF/local_define.php"
  chmod 640 "$CONF/local_define.php"
  ls -ld "$WEB" "$CONF" "$VAR" "$LOG"
}

phase_init() {
  echo "### Installation de la base GLPI (bin/console, fr_FR)"
  if [ ! -f "$CONF/config_db.php" ]; then
    $CONSOLE database:install -n -H localhost -d glpi -u glpi -p "$GLPI_DB_PW" -L fr_FR --no-telemetry
  fi
  $CONSOLE database:enable_timezones -n
  $CONSOLE config:set timezone Europe/Zurich -n
  $CONSOLE config:set url_base https://srv-gsi-01.schaffter.lan -n

  echo "### Suppression de install/install.php"
  rm -f "$WEB/install/install.php"

  echo "### Droits stricts sur la configuration (clé de chiffrement, accès BDD)"
  chown -R www-data:www-data "$CONF"
  chmod 750 "$CONF"
  chmod 640 "$CONF"/*

  echo "### Comptes par défaut : nouveaux mots de passe forts, normal et post-only désactivés"
  $CONSOLE user:reset_password -n -p "$PW_GLPI" glpi || echo "  (déjà fait)"
  $CONSOLE user:reset_password -n -p "$PW_TECH" tech || echo "  (déjà fait)"
  $CONSOLE user:reset_password -n -p "$PW_NORMAL" normal || echo "  (déjà fait)"
  $CONSOLE user:reset_password -n -p "$PW_POST_ONLY" post-only || echo "  (déjà fait)"
  $CONSOLE user:disable -n normal || echo "  (déjà fait)"
  $CONSOLE user:disable -n post-only || echo "  (déjà fait)"
  echo "### Super-admin nominatif : $GLPI_SUPERADMIN (glpi reste le compte de secours)"
  if ! mariadb -N glpi -e "SELECT 1 FROM glpi_users WHERE name='$GLPI_SUPERADMIN'" | grep -q 1; then
    $CONSOLE user:create -n -p "$PW_DIBRAHIMOVIC" "$GLPI_SUPERADMIN"
  fi
  # user:grant attend l'ID du profil (4 = Super-Admin), pas son nom
  if ! mariadb -N glpi -e "SELECT 1 FROM glpi_profiles_users pu JOIN glpi_users u ON u.id=pu.users_id WHERE u.name='$GLPI_SUPERADMIN' AND pu.profiles_id=4" | grep -q 1; then
    $CONSOLE user:grant -n -p 4 -e 0 -r "$GLPI_SUPERADMIN"
  fi
  # user:create attribue aussi le profil par défaut (Self-Service) : on le retire et Super-Admin devient le profil par défaut
  mariadb glpi -e "UPDATE glpi_users SET realname='Ibrahimovic', firstname='Danis', profiles_id=4 WHERE name='$GLPI_SUPERADMIN';
    DELETE pu FROM glpi_profiles_users pu JOIN glpi_users u ON u.id=pu.users_id WHERE u.name='$GLPI_SUPERADMIN' AND pu.profiles_id<>4;"

  echo "### Politique de mots de passe des comptes locaux (8 caractères min. : mot de passe commun du labo)"
  for kv in use_password_security=1 password_min_length=8 password_need_number=1 \
            password_need_letter=1 password_need_caps=1 password_need_symbol=1; do
    $CONSOLE config:set "${kv%%=*}" "${kv#*=}" -n
  done

  echo "### Cron GLPI par le cron système (www-data, chaque minute), actions automatiques en mode CLI"
  cat > /etc/cron.d/glpi <<EOF
# Actions automatiques GLPI - POC Schaffter Pives
* * * * * www-data /usr/bin/php $WEB/front/cron.php >/dev/null 2>&1
EOF
  mariadb glpi -e "UPDATE glpi_crontasks SET mode=2"   # 2 = CLI (cron système)

  echo "### Contrôle des prérequis"
  $CONSOLE system:check_requirements -n
  $CONSOLE system:status -n 2>&1 | head -40 || true
}

phase_backup() {
  # Sauvegarde juste après l'installation (demandée par l'énoncé) : base + documents + config
  local D=/var/backups/glpi TS
  TS=$(date +%Y%m%d-%H%M)
  install -d -m 700 "$D"
  mariadb-dump --single-transaction --routines --triggers glpi | gzip > "$D/glpi-db-$TS.sql.gz"
  tar -czf "$D/glpi-files-$TS.tar.gz" -C / etc/glpi var/lib/glpi
  chmod 600 "$D"/*-"$TS".*
  ls -lh "$D"
}

phase_ldapsync() {
  echo "### Synchronisation automatique des utilisateurs LDAP (chaque nuit à 02:15, www-data)"
  cat > /etc/cron.d/glpi-ldapsync <<EOF
# Synchronisation des utilisateurs GLPI avec l'annuaire SRV-LIN1-01 (POC Schaffter Pives)
15 2 * * * www-data /usr/bin/php $WEB/bin/console ldap:synchronize_users -n >> $LOG/ldapsync.log 2>&1
EOF
  $CONSOLE ldap:synchronize_users -n 2>&1 | tail -15
}

phase_api() {
  echo "### API REST : activée, accès limité au poste d'administration 10.10.10.1, jeton personnel du super-admin"
  $CONSOLE config:set enable_api 1 -n
  $CONSOLE config:set enable_api_login_credentials 0 -n
  $CONSOLE config:set enable_api_login_external_token 1 -n
  $CONSOLE config:set url_base_api https://srv-gsi-01.schaffter.lan/apirest.php -n
  # 168430081 = 10.10.10.1 (entier) ; pas de jeton d'application (accès déjà restreint par IP)
  mariadb glpi -e "INSERT INTO glpi_apiclients (entities_id,is_recursive,name,date_mod,is_active,ipv4_range_start,ipv4_range_end,dolog_method,comment)
    SELECT 0,1,'POC - poste d''administration 10.10.10.1',NOW(),1,168430081,168430081,0,'Scripts de configuration du POC (glpi/api)'
    FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM glpi_apiclients WHERE ipv4_range_start=168430081);"
  # api_token est stocké chiffré par GLPI (clé /etc/glpi/glpicrypt.key, XChaCha20-Poly1305, base64(nonce.chiffré))
  local ENC
  ENC=$(API_USER_TOKEN="$API_USER_TOKEN" php -r '
    $k = file_get_contents("/etc/glpi/glpicrypt.key");
    $n = random_bytes(SODIUM_CRYPTO_AEAD_XCHACHA20POLY1305_IETF_NPUBBYTES);
    echo base64_encode($n . sodium_crypto_aead_xchacha20poly1305_ietf_encrypt(getenv("API_USER_TOKEN"), $n, $n, $k));')
  mariadb glpi -e "UPDATE glpi_users SET api_token='$ENC', api_token_date=NOW() WHERE name='$GLPI_SUPERADMIN';"
  mariadb glpi -e "SELECT id,name,is_active,INET_NTOA(ipv4_range_start) ip FROM glpi_apiclients"
}

phase_plugin() {
  local V=1.7.0
  echo "### Plugin GLPI Inventory $V (découverte réseau / inventaire SNMP)"
  if [ ! -d "$VAR/marketplace/glpiinventory" ]; then
    curl -fsSL -o /tmp/gi.tar.bz2 "https://github.com/glpi-project/glpi-inventory-plugin/releases/download/$V/glpi-glpiinventory-$V.tar.bz2"
    sha256sum /tmp/gi.tar.bz2
    tar -xjf /tmp/gi.tar.bz2 -C "$VAR/marketplace/"
    rm /tmp/gi.tar.bz2
    chown -R www-data:www-data "$VAR/marketplace/glpiinventory"
  fi
  $CONSOLE plugin:install -n -u "$GLPI_SUPERADMIN" glpiinventory || true
  $CONSOLE plugin:activate -n glpiinventory || true
  $CONSOLE plugin:list -n 2>&1 | tail -5
  echo "### ufw : l'agent local écoute sur 62354 (déclenchement d'inventaire depuis GLPI)"
  ufw allow from 10.10.10.0/24 to any port 62354 proto tcp >/dev/null
  ufw status | grep 62354
}

case "${1:-all}" in
  plugin)   phase_plugin ;;
  api)      phase_api ;;
  ldapsync) phase_ldapsync ;;
  system) phase_system ;;
  glpi)   phase_glpi ;;
  init)   phase_init ;;
  backup) phase_backup ;;
  all)    phase_system; phase_glpi; phase_init ;;
  *) echo "phase inconnue"; exit 1 ;;
esac
