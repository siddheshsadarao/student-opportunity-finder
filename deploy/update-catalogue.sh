#!/usr/bin/env bash
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo 'Run as root.' >&2; exit 1; }
SOURCE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP=/var/www/sof
BACKUP="/root/sof-backups/catalogue-$(date +%Y%m%d-%H%M%S)"
install -d -m 700 "$BACKUP"
sudo -u postgres pg_dump -Fc student_opportunity_finder > "$BACKUP/database.dump"
tar --exclude=node_modules --exclude=venv --exclude=storage --exclude='__pycache__' \
  -czf "$BACKUP/code.tar.gz" -C "$APP" backend/src ingestion database
chmod 600 "$BACKUP/database.dump" "$BACKUP/code.tar.gz"
for file in backend/src/config/db.js backend/src/controllers/opportunityController.js \
  backend/src/utils/balancedFeed.js backend/src/utils/sourceDiversity.js \
  ingestion/config.py ingestion/common.py ingestion/run.py ingestion/adapters/hackalendar.py \
  database/migration_011_hackalendar.sql; do
  install -D -o sof -g sof -m 644 "$SOURCE/$file" "$APP/$file"
done
sudo -u postgres psql -v ON_ERROR_STOP=1 -d student_opportunity_finder \
  -f "$APP/database/migration_011_hackalendar.sql"
cd "$APP/backend"
node --check src/controllers/opportunityController.js
node --check src/utils/balancedFeed.js
systemctl restart sof-api
systemctl is-active --quiet sof-api
echo "Catalogue update installed. Backup: $BACKUP"
