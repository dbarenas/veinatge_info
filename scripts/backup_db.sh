#!/usr/bin/env bash
# Backup atómico de SQLite (seguro con WAL). Programar en cron:
#   0 3 * * * /app/scripts/backup_db.sh
set -euo pipefail
DB="${INC_DB_PATH:-data/db/incidencias.sqlite3}"
DEST="${1:-data/backups}"
mkdir -p "$DEST"
sqlite3 "$DB" ".backup '$DEST/incidencias-$(date +%Y%m%d-%H%M%S).sqlite3'"
ls -t "$DEST"/incidencias-*.sqlite3 | tail -n +15 | xargs -r rm --  # conserva 14
