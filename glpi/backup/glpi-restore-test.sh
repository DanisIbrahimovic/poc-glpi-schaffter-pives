#!/usr/bin/env bash
# Test de restauration de la dernière sauvegarde GLPI, SANS toucher à la production :
# - la base est restaurée dans une base temporaire glpi_restore_test, puis comparée à la base glpi
# - l'archive de fichiers est extraite dans /tmp/glpi-restore-test et contrôlée
# Procédure de restauration réelle : voir docs (chapitre Mises à jour et sauvegardes).
set -euo pipefail
DEST=/var/backups/glpi
DB=$(ls -1t "$DEST"/glpi-db-*.sql.gz | head -1)
FILES=$(ls -1t "$DEST"/glpi-files-*.tar.gz | head -1)
echo "Dump    : $DB ($(du -h "$DB" | cut -f1))"
echo "Fichiers: $FILES ($(du -h "$FILES" | cut -f1))"
SUM="${DB%-db-*}"; SUM="$SUM-$(basename "$DB" | sed 's/glpi-db-//; s/.sql.gz//').sha256"
[ -f "$SUM" ] && (cd "$DEST" && sha256sum -c "$SUM")

mariadb -e "DROP DATABASE IF EXISTS glpi_restore_test; CREATE DATABASE glpi_restore_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
zcat "$DB" | mariadb glpi_restore_test
echo "Comparaison production / restauration :"
for t in glpi_users glpi_entities glpi_computers glpi_printers glpi_networkequipments glpi_tickets glpi_itilcategories glpi_rules; do
  a=$(mariadb -N -e "SELECT COUNT(*) FROM glpi.$t"); b=$(mariadb -N -e "SELECT COUNT(*) FROM glpi_restore_test.$t")
  printf '  %-26s prod=%-5s restauré=%-5s %s\n' "$t" "$a" "$b" "$([ "$a" = "$b" ] && echo OK || echo 'DIFF (données créées depuis la sauvegarde)')"
done
mariadb -e "DROP DATABASE glpi_restore_test"

rm -rf /tmp/glpi-restore-test && mkdir -p /tmp/glpi-restore-test
tar -xzf "$FILES" -C /tmp/glpi-restore-test
for f in etc/glpi/config_db.php etc/glpi/glpicrypt.key etc/glpi/local_define.php var/lib/glpi/marketplace/glpiinventory/setup.php; do
  [ -f "/tmp/glpi-restore-test/$f" ] && echo "  présent : /$f" || echo "  MANQUANT : /$f"
done
echo "  documents : $(find /tmp/glpi-restore-test/var/lib/glpi -type f | wc -l) fichiers"
rm -rf /tmp/glpi-restore-test
echo "Test de restauration terminé"
