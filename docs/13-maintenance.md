# Mises à jour et sauvegardes

## Planification

| Quoi | Quand | Qui | Comment |
|---|---|---|---|
| Correctifs de sécurité Debian (toutes les VM) | chaque jour, automatique | `unattended-upgrades` | `/etc/apt/apt.conf.d/20auto-upgrades` ; rapport dans `/var/log/unattended-upgrades/` et `apt-listchanges` |
| Mises à jour Debian non critiques | 1er mardi du mois | responsable informatique | snapshot → `apt update && apt full-upgrade` → contrôle des services |
| Sauvegarde GLPI (base + config + documents + plugins) | chaque nuit 01:30 | cron root | `/usr/local/sbin/glpi-backup.sh`, rétention 14 jours |
| Synchronisation LDAP | chaque nuit 02:15 | cron www-data | `bin/console ldap:synchronize_users` |
| Test de restauration | 1 fois par trimestre | responsable informatique | `/usr/local/sbin/glpi-restore-test.sh` |
| Veille des versions GLPI / GLPI Inventory / GLPI Agent | 1 fois par mois | responsable informatique | pages *releases* GitHub ; procédure ci-dessous |
| Mise à jour des agents | à chaque version serveur | responsable informatique | paquet `.deb` (Linux), MSI silencieux / GPO (Windows), même version que le serveur |
| Renouvellement des certificats | avant expiration (825 jours) | responsable informatique | `infra/pki/make-pki.sh` |

## Sauvegarde nocturne

`glpi/backup/glpi-backup.sh` (installé dans `/usr/local/sbin`, `/etc/cron.d/glpi-backup` : `30 1 * * * root`) :

```
mariadb-dump --single-transaction --routines --triggers --events glpi | gzip -9 > glpi-db-<date>.sql.gz
tar -czf glpi-files-<date>.tar.gz --exclude=var/lib/glpi/_cache --exclude=var/lib/glpi/_sessions \
    -C / etc/glpi var/lib/glpi          # config + clé de chiffrement, documents, marketplace (plugins)
sha256sum … > glpi-<date>.sha256        # contrôle d'intégrité
find /var/backups/glpi -name 'glpi-*' -mtime +14 -delete      # rétention 14 jours
```

```
$ ls -lh /var/backups/glpi
-rw------- 1 root root 268K glpi-db-20261119-1226.sql.gz
-rw------- 1 root root 2.1M glpi-files-20261119-1226.tar.gz
-rw------- 1 root root  229 glpi-20261119-1226.sha256
```

## Test de restauration (réalisé)

`glpi/backup/glpi-restore-test.sh` restaure la dernière sauvegarde **sans toucher à la production** : base dans `glpi_restore_test`, fichiers dans `/tmp`, puis comparaison.

```
/var/backups/glpi/glpi-db-20261119-1226.sql.gz: Réussi
/var/backups/glpi/glpi-files-20261119-1226.tar.gz: Réussi
  glpi_users       prod=31   restauré=31   OK
  glpi_computers   prod=8    restauré=8    OK
  glpi_tickets     prod=6    restauré=6    OK
  glpi_rules       prod=134  restauré=134  OK
  présent : /etc/glpi/config_db.php
  présent : /etc/glpi/glpicrypt.key
  présent : /var/lib/glpi/marketplace/glpiinventory/setup.php
Test de restauration terminé
```

**Restauration réelle** (après sinistre) :

```
sudo -u www-data php bin/console maintenance:enable
systemctl stop cron
mariadb -e "DROP DATABASE glpi; CREATE DATABASE glpi CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
zcat glpi-db-<date>.sql.gz | mariadb glpi
tar -xzf glpi-files-<date>.tar.gz -C /          # /etc/glpi (dont glpicrypt.key) et /var/lib/glpi
chown -R www-data:www-data /etc/glpi /var/lib/glpi
systemctl start cron
sudo -u www-data php bin/console maintenance:disable
```

La clé `glpicrypt.key` doit être restaurée avec la base : sans elle, les mots de passe chiffrés (bind LDAP, jetons) sont illisibles.

## Procédure de mise à jour de GLPI et du plugin

1. **Vérifier** (une fois par mois) les releases de GLPI, GLPI Inventory et GLPI Agent, et la compatibilité annoncée (`setup.php` du plugin : versions min/max de GLPI).
2. **Snapshot** VMware de SRV-GSI-01.
3. **Sauvegarde** : `/usr/local/sbin/glpi-backup.sh`.
4. **Mode maintenance** : `bin/console maintenance:enable`.
5. **Nouvelle version** : extraire l'archive dans un nouveau dossier, recopier `inc/downstream.php`, basculer `/var/www/glpi` (la config, les documents et les plugins sont hors du dossier web et ne bougent pas) ; plugin : remplacer `/var/lib/glpi/marketplace/glpiinventory`.
6. `sudo -u www-data php bin/console database:update` puis `plugin:install`/`plugin:activate` si le plugin le demande.
7. **Vérifications** : `bin/console system:check_requirements`, `database:check_schema_integrity`, connexion LDAP, un inventaire d'agent, une découverte SNMP, création d'un ticket.
8. **Fin du mode maintenance** : `bin/console maintenance:disable`. En cas de problème : retour au snapshot.

Au 19.11.2026, GLPI 12.0.2 et GLPI Inventory 1.7.0 sont les dernières versions : aucune mise à jour mineure n'était disponible pour un essai réel.

**Agents** : Linux `apt install ./glpi-agent_<version>_all.deb` (la configuration de `conf.d/` est conservée) ; Windows : même commande `msiexec /i … /quiet` avec la nouvelle version (mise à jour en place), idéalement par GPO.
