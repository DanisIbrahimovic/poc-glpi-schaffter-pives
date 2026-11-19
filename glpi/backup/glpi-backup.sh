#!/usr/bin/env bash
# Sauvegarde nocturne de GLPI (SRV-GSI-01) : base + configuration + documents/marketplace, rétention 14 jours.
# Installé dans /usr/local/sbin/glpi-backup.sh, lancé par /etc/cron.d/glpi-backup (01:30, root).
set -euo pipefail
DEST=/var/backups/glpi
KEEP_DAYS=14
TS=$(date +%Y%m%d-%H%M)
LOG=/var/log/glpi/backup.log
umask 077
mkdir -p "$DEST"
{
  echo "=== $(date -Is) début sauvegarde $TS"
  # Base : transaction cohérente sans bloquer GLPI (InnoDB)
  mariadb-dump --single-transaction --routines --triggers --events glpi | gzip -9 > "$DEST/glpi-db-$TS.sql.gz"
  # Fichiers : configuration (clé de chiffrement !), documents, marketplace (plugins) ; cache et sessions exclus
  tar -czf "$DEST/glpi-files-$TS.tar.gz" --exclude=var/lib/glpi/_cache --exclude=var/lib/glpi/_sessions \
      -C / etc/glpi var/lib/glpi
  # Contrôle d'intégrité minimal
  gzip -t "$DEST/glpi-db-$TS.sql.gz" && tar -tzf "$DEST/glpi-files-$TS.tar.gz" >/dev/null
  sha256sum "$DEST/glpi-db-$TS.sql.gz" "$DEST/glpi-files-$TS.tar.gz" > "$DEST/glpi-$TS.sha256"
  # Rétention
  find "$DEST" -maxdepth 1 -type f -name 'glpi-*' -mtime +"$KEEP_DAYS" -print -delete
  du -sh "$DEST"/glpi-*"$TS"* | sed 's/^/  /'
  echo "=== $(date -Is) fin sauvegarde"
} >> "$LOG" 2>&1
