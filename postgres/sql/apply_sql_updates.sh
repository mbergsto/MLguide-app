#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SQL_DIR="$SCRIPT_DIR/sql/updates"
DB_CONTAINER="${DB_CONTAINER:-mlguide-db}"

if ! command -v docker >/dev/null 2>&1; then
  echo "Error: docker command not found."
  exit 1
fi

if [ ! -d "$SQL_DIR" ]; then
  echo "Error: SQL directory not found: $SQL_DIR"
  exit 1
fi

mapfile -t sql_files < <(find "$SQL_DIR" -maxdepth 1 -type f -name '*.sql' | sort)

if [ "${#sql_files[@]}" -eq 0 ]; then
  echo "No SQL update files found in $SQL_DIR"
  exit 0
fi

echo "Applying ${#sql_files[@]} SQL update file(s) to container: $DB_CONTAINER"

for sql_file in "${sql_files[@]}"; do
  echo "-> Applying: $(basename "$sql_file")"
  docker exec -i "$DB_CONTAINER" sh -lc 'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < "$sql_file"
done

echo "SQL updates completed."
