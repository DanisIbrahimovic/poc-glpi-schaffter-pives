# Installation

## SRV-LIN1-01 : annuaire OpenLDAP

Script : `ldap/deploy-ldap.sh` (depuis le poste d'administration) → `ldap/rebuild-ldap.sh` (exécuté en root sur SRV-LIN1-01). Il reconstruit l'annuaire complet à partir des LDIF versionnés.

| Étape | Commande / fichier | Résultat |
|---|---|---|
| 1. Installation | `debconf-set-selections` (domaine `schaffter.lan`, organisation, mot de passe admin) puis `apt install slapd ldap-utils` et `dpkg-reconfigure slapd` | Base `dc=schaffter,dc=lan`, admin `cn=admin,dc=schaffter,dc=lan` |
| 2. Certificats | `/etc/ldap/tls/` : `ca.crt`, `srv-lin1-01.crt`, clé en `640 root:openldap` | Certificat signé par la CA du labo (SAN : FQDN, nom court, IP) |
| 3. Modules | `01-modules.ldif` : `memberof`, `refint` | |
| 4. Overlays et index | `02-overlays.ldif` : overlay *memberOf* (`groupOfNames` / `member` → `memberOf`), *refint*, index `mail`, `memberOf` | `memberOf` calculé automatiquement |
| 5. StartTLS | `03-tls.ldif` : CA, certificat, clé, TLS ≥ 1.2 | |
| 6. ACL | `04-acl.ldif` | voir chapitre Sécurité |
| 7. Données | `10-structure.ldif` (`ou=users`, `ou=groups`, `ou=services`), `20-services.ldif` (`glpi-bind`), `30-users.ldif` (24 comptes `inetOrgPerson`), `40-groups.ldif` (14 groupes) | Générés par `ldap/gen-ldif.py`, **sans mot de passe** |
| 8. Mots de passe | `ldappasswd -T <fichier>` pour chaque compte | Hachés `{SSHA}` par slapd |
| 9. Chiffrement obligatoire | `05-require-tls.ldif` : `olcSecurity: simple_bind=128` | Aucun bind par mot de passe sans TLS |
| 10. Pare-feu | `ufw` : 22/tcp, 389/tcp depuis 10.10.10.0/24 | |

Groupes : `g-direction`, `g-marketing`, `g-exploitation`, `g-informatique`, `g-facilities`, `g-service-clientele`, `g-clientele-yverdon`, `g-clientele-reconvilier`, `g-rh`, `g-finances`, `g-production`, `g-rd` + `g-directeurs` (tous les directeurs et responsables) et `g-techniciens` (service informatique). Chaque département a au moins un responsable et un employé (prénom.nom), plus `resp.info` (responsable informatique) et deux autres informaticiens (`kevin.morel` helpdesker, `nicolas.jeanneret` non helpdesker).

**Vérification depuis SRV-GSI-01** (`ldap/test-ldap-from-gsi.sh`) :

```
$ ldapsearch -LLL -ZZ -H ldap://srv-lin1-01.schaffter.lan -D cn=glpi-bind,ou=services,dc=schaffter,dc=lan -y bind.pw \
    -b ou=users,dc=schaffter,dc=lan "(uid=resp.info)" uid cn mail memberOf
dn: uid=resp.info,ou=users,dc=schaffter,dc=lan
uid: resp.info
cn: Danis Ibrahimovic
mail: resp.info@schaffter.lan
memberOf: cn=g-informatique,ou=groups,dc=schaffter,dc=lan
memberOf: cn=g-techniciens,ou=groups,dc=schaffter,dc=lan
  utilisateurs : 24      groupes : 14
3. Sans chiffrement : [OK] refusé : Confidentiality required (13)
4. [OK] aucun userPassword renvoyé
6. Anonyme : [OK] 0 entrée
7. Bind utilisateur julien.favre en StartTLS : [OK]
8. Certificat : issuer=Schaffter Pives Lab CA – Verify return code: 0 (ok)
```

## SRV-GSI-01 : GLPI 12.0.2

Script : `glpi/deploy-glpi.sh <phase>` → `glpi/install-glpi.sh` sur le serveur. Phases `system`, `glpi`, `init`, `backup`.

### 1. Pile LAMP et extension LDAP de PHP

```
apt install apache2 mariadb-server php8.4-fpm php8.4-cli php8.4-mysql php8.4-ldap php8.4-curl \
  php8.4-gd php8.4-intl php8.4-xml php8.4-zip php8.4-bz2 php8.4-mbstring php8.4-bcmath \
  php8.4-opcache php8.4-apcu php8.4-snmp
$ php -m | grep ldap
ldap
```

L'extension **php-ldap** demandée par l'énoncé est donc installée ; le contrôle des prérequis GLPI l'affiche « [SUGGÉRÉ] ldap extension – [OK] ».

### 2. Base de données

Équivalent de `mariadb-secure-installation` en SQL (comptes anonymes supprimés, root limité à localhost, base `test` supprimée), base `glpi` en `utf8mb4_unicode_ci`, utilisateur `glpi@localhost` avec **tous les droits sur `glpi.*` uniquement**. MariaDB n'écoute que sur `127.0.0.1`. Fuseaux horaires chargés et droit demandé par GLPI :

```
mariadb-tzinfo-to-sql /usr/share/zoneinfo | mariadb mysql
GRANT SELECT ON mysql.time_zone_name TO 'glpi'@'localhost';
```

### 3. Fichiers de GLPI hors de l'arborescence web

Archive officielle `glpi-12.0.2.tgz` (SHA-256 `028d9d27…d50359`) extraite dans `/var/www/glpi`, propriété de root (code en lecture seule pour Apache). Selon la documentation GLPI :

| Données | Emplacement | Déclaré dans |
|---|---|---|
| Configuration | `/etc/glpi` | `inc/downstream.php` (`GLPI_CONFIG_DIR`) |
| Documents, sessions, cache | `/var/lib/glpi` | `/etc/glpi/local_define.php` (`GLPI_VAR_DIR`) |
| Plugins (marketplace) | `/var/lib/glpi/marketplace` | `GLPI_MARKETPLACE_DIR` |
| Journaux | `/var/log/glpi` | `GLPI_LOG_DIR` |

### 4. Installation en ligne de commande

```
sudo -u www-data php bin/console database:install -H localhost -d glpi -u glpi -p ****** -L fr_FR --no-telemetry
sudo -u www-data php bin/console database:enable_timezones
sudo -u www-data php bin/console config:set timezone Europe/Zurich
sudo -u www-data php bin/console system:check_requirements      # tout [OK]
rm /var/www/glpi/install/install.php
```

Cron système (`/etc/cron.d/glpi`) : `* * * * * www-data php /var/www/glpi/front/cron.php`, et toutes les actions automatiques en mode **CLI**.

![Page de connexion](images/ldap-00-page-login-avant.png)

### 5. Sauvegarde juste après l'installation

Faite **dès la fin de l'installation, avant toute configuration**, comme demandé :

```
mariadb-dump --single-transaction --routines --triggers glpi | gzip > /var/backups/glpi/glpi-db-20261119-0901.sql.gz
tar -czf /var/backups/glpi/glpi-files-20261119-0901.tar.gz -C / etc/glpi var/lib/glpi
$ ls -lh /var/backups/glpi
-rw------- 1 root root 119K 19 nov 09:01 glpi-db-20261119-0901.sql.gz
-rw------- 1 root root 433K 19 nov 09:01 glpi-files-20261119-0901.tar.gz
```

+ snapshot VMware `03-glpi-installe`. La base contient les données, l'archive la **configuration (dont la clé de chiffrement `glpicrypt.key`)** et les documents. La restauration est décrite au chapitre 13.

### 6. Plugin GLPI Inventory

Archive `glpi-glpiinventory-1.7.0.tar.bz2` extraite dans `/var/lib/glpi/marketplace` puis :

```
sudo -u www-data php bin/console plugin:install -u dibrahimovic glpiinventory
sudo -u www-data php bin/console plugin:activate glpiinventory
```

Dans l'interface : *Configuration > Plugins* → GLPI Inventory 1.7.0 « Activé ».
