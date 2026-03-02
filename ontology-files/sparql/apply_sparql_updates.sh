set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
UPDATES_DIR="$SCRIPT_DIR/updates"
BACKEND_CONTAINER="${BACKEND_CONTAINER:-mlguide-backend}"

if ! command -v docker >/dev/null 2>&1; then
  echo "Error: docker command not found."
  exit 1
fi

if [ ! -d "$UPDATES_DIR" ]; then
  echo "Error: SPARQL updates directory not found: $UPDATES_DIR"
  exit 1
fi

mapfile -t update_files < <(find "$UPDATES_DIR" -maxdepth 1 -type f -name '*.ru' | sort)

if [ "${#update_files[@]}" -eq 0 ]; then
  echo "No SPARQL update files found in $UPDATES_DIR"
  exit 0
fi

echo "Applying ${#update_files[@]} SPARQL update file(s) via container: $BACKEND_CONTAINER"

for update_file in "${update_files[@]}"; do
  echo "-> Applying: $(basename "$update_file")"
  docker exec -i "$BACKEND_CONTAINER" python -c '
import os
import sys
import requests

sparql = sys.stdin.read()
base = os.environ["GRAPHDB_BASE_URL"]
repo = os.environ["GRAPHDB_REPO_ID"]
url = base + "/repositories/" + repo + "/statements"

response = requests.post(
    url,
    data=sparql.encode("utf-8"),
    headers={"Content-Type": "application/sparql-update"},
    timeout=30,
)
response.raise_for_status()
print("status:", response.status_code)
' < "$update_file"
done

echo "SPARQL updates completed."
