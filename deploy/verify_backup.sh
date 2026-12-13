#!/usr/bin/env bash
# Prove a backup can be restored, without touching the live data:
#
#   deploy/verify_backup.sh backups/20261129T031500Z
#
# Checks the SHA256SUMS, restores database.dump into a temporary database inside the db
# container, compares the row count of every table with the live database, lists the files
# archive, then drops the temporary database. Counts can differ by the changes made since the
# backup; a table that is missing or empty in the backup but not live is flagged.
#
# Production (default) uses compose.prod.yml; for the local development stack:
#   COMPOSE_FILE=docker-compose.yml COMPOSE_PROJECT=mimystouchup deploy/verify_backup.sh <dir>
set -euo pipefail
cd "$(dirname "$0")/.."
export MSYS_NO_PATHCONV=1

SRC="${1:?usage: deploy/verify_backup.sh <backup directory>}"
PROJECT="${COMPOSE_PROJECT:-mimystouchup-prod}"
COMPOSE=(docker compose -p "$PROJECT" -f "${COMPOSE_FILE:-compose.prod.yml}")
TMP_DB="restore_check_$(date -u +%s)"

(cd "$SRC" && sha256sum --check --quiet SHA256SUMS)
echo "Checksums OK."

cleanup() {
  "${COMPOSE[@]}" exec -T db sh -c "dropdb -U \"\$POSTGRES_USER\" --if-exists $TMP_DB" || true
}
trap cleanup EXIT

"${COMPOSE[@]}" exec -T db sh -c "createdb -U \"\$POSTGRES_USER\" $TMP_DB"
"${COMPOSE[@]}" exec -T db sh -c \
  "pg_restore -U \"\$POSTGRES_USER\" -d $TMP_DB --no-owner --no-acl --exit-on-error" \
  < "$SRC/database.dump"
echo "Database restored into a temporary copy."

COUNT_SQL="SELECT table_name, (xpath('/row/c/text()', query_to_xml(format('SELECT count(*) AS c FROM %I', table_name), false, true, '')))[1]::text::int
FROM information_schema.tables WHERE table_schema = 'public' AND table_type = 'BASE TABLE' ORDER BY 1"
counts() {
  "${COMPOSE[@]}" exec -T db sh -c "psql -U \"\$POSTGRES_USER\" -d $1 -At -F ' ' -c \"$COUNT_SQL\""
}
LIVE_DB=$("${COMPOSE[@]}" exec -T db sh -c 'echo "$POSTGRES_DB"' | tr -d '\r')
join -a1 -e MISSING -o 0,1.2,2.2 <(counts "$LIVE_DB" | tr -d '\r' | sort) \
  <(counts "$TMP_DB" | tr -d '\r' | sort) > "$SRC/.verify-counts" || true

problems=0
printf "%-45s %10s %10s\n" "table" "live" "backup"
while read -r table live backup; do
  flag=""
  if [ "$backup" = "MISSING" ] || { [ "$backup" = "0" ] && [ "$live" != "0" ]; }; then
    flag="  <-- check"; problems=$((problems + 1))
  fi
  printf "%-45s %10s %10s%s\n" "$table" "$live" "$backup" "$flag"
done < "$SRC/.verify-counts"
rm -f "$SRC/.verify-counts"

files=$(tar -tzf "$SRC/files.tar.gz" | grep -vc '/$' || true)
echo "Files archive readable: $files files."

if [ "$problems" -gt 0 ]; then
  echo "Backup verified with $problems table(s) to check (see above)."
  exit 1
fi
echo "Backup verified: it restores and every table is present."
