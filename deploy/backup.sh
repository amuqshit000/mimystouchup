#!/usr/bin/env bash
# Back up the live site: the PostgreSQL database plus all uploaded files (public images and
# private customer photos). Run on the server from any directory, e.g. nightly from cron:
#
#   15 3 * * *  /srv/mimystouchup/deploy/backup.sh >> /var/log/mimystouchup-backup.log 2>&1
#
# Writes backups/<UTC timestamp>/{database.dump,files.tar.gz,SHA256SUMS} and keeps the newest
# $KEEP (default 14). Copy the backups directory off the server as well (see deploy/README.md).
set -euo pipefail
cd "$(dirname "$0")/.."
export MSYS_NO_PATHCONV=1  # keep container paths intact when run from Git Bash on Windows

PROJECT="${COMPOSE_PROJECT:-mimystouchup-prod}"
COMPOSE=(docker compose -p "$PROJECT" -f compose.prod.yml)
DEST="${1:-backups}"
KEEP="${KEEP:-14}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT="$DEST/$STAMP"
mkdir -p "$OUT"
trap 'echo "Backup FAILED; removing incomplete $OUT" >&2; rm -rf "$OUT"' ERR

echo "[$STAMP] database..."
"${COMPOSE[@]}" exec -T db sh -c \
  'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --format=custom --no-owner --no-acl' \
  > "$OUT/database.dump"

echo "[$STAMP] uploaded files..."
"${COMPOSE[@]}" exec -T web tar -C /app/var -czf - media private > "$OUT/files.tar.gz"

# A dump that pg_restore can't read is worse than no backup: check it now.
"${COMPOSE[@]}" exec -T db pg_restore --list < "$OUT/database.dump" > /dev/null
tar -tzf "$OUT/files.tar.gz" > /dev/null

(cd "$OUT" && sha256sum database.dump files.tar.gz > SHA256SUMS)
trap - ERR

# Keep the newest $KEEP backups.
ls -1d "$DEST"/*/ 2>/dev/null | sort | head -n -"$KEEP" | xargs -r rm -rf

echo "[$STAMP] backup complete: $OUT ($(du -sh "$OUT" | cut -f1))"
