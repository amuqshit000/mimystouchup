#!/usr/bin/env bash
# Restore a backup made by backup.sh. REPLACES the current database and uploaded files.
#
#   deploy/restore.sh backups/20261129T031500Z           (asks for confirmation)
#   deploy/restore.sh backups/20261129T031500Z --yes
#
# The website and worker are stopped during the restore and started again afterwards.
set -euo pipefail
cd "$(dirname "$0")/.."
export MSYS_NO_PATHCONV=1  # keep container paths intact when run from Git Bash on Windows

SRC="${1:?usage: deploy/restore.sh <backup directory> [--yes]}"
PROJECT="${COMPOSE_PROJECT:-mimystouchup-prod}"
COMPOSE=(docker compose -p "$PROJECT" -f compose.prod.yml)

(cd "$SRC" && sha256sum --check --quiet SHA256SUMS)
echo "Backup $SRC verified."

if [ "${2:-}" != "--yes" ]; then
  read -r -p "This replaces ALL data in project '$PROJECT'. Type 'restore' to continue: " answer
  [ "$answer" = "restore" ] || { echo "Cancelled."; exit 1; }
fi

echo "Stopping the website and worker..."
"${COMPOSE[@]}" stop web worker >/dev/null

echo "Restoring the database..."
"${COMPOSE[@]}" exec -T db sh -c \
  'dropdb -U "$POSTGRES_USER" --if-exists --force "$POSTGRES_DB" && createdb -U "$POSTGRES_USER" "$POSTGRES_DB"'
"${COMPOSE[@]}" exec -T db sh -c \
  'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --no-owner --no-acl --exit-on-error' \
  < "$SRC/database.dump"

echo "Restoring uploaded files..."
"${COMPOSE[@]}" run --rm --no-deps -T --entrypoint sh web -c \
  'rm -rf /app/var/media/* /app/var/private/* && tar -C /app/var -xzf -' < "$SRC/files.tar.gz"

echo "Starting the website and worker..."
"${COMPOSE[@]}" up -d web worker >/dev/null
echo "Restore complete."
