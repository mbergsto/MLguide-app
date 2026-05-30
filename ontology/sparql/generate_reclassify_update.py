# Convert article-retrieval/reclassify_changes.csv (produced by
# scripts/reclassify_audit.py) into a SPARQL update file under sparql/update/.
#
# The update is surgical and idempotent: it DELETEs only the areas the audit
# marked as removed and INSERTs only the ones marked as added, keyed by each
# article's URI. DELETE DATA on an absent triple and INSERT DATA on an existing
# triple are both no-ops, so the file is safe to re-run.
#
# Usage:
#   cd ontology/sparql
#   python generate_reclassify_update.py
#   python generate_reclassify_update.py --csv /path/to/reclassify_changes.csv

from __future__ import annotations

import argparse
import csv
import re
from datetime import datetime
from pathlib import Path

SPARQL_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SPARQL_DIR.parent.parent
DEFAULT_CSV = PROJECT_ROOT / "article-retrieval" / "reclassify_changes.csv"

# Mirrors db_services.graphd_service: how article URIs and ml_area IRIs are built.
BASE = "http://example.com/ml-articles/"
AREA_LOCAL = {
    "supervised": "supervised_learning",
    "unsupervised": "unsupervised_learning",
    "reinforcement": "reinforcement_learning",
}


def sanitize(text: str) -> str:
    text = str(text).replace("/", "_")
    return re.sub(r"[^A-Za-z0-9_]", "_", text)


def article_uri(doi: str) -> str:
    return f"{BASE}doi_{sanitize(doi)}"


def split_labels(cell: str) -> list[str]:
    return [item.strip() for item in (cell or "").split(";") if item.strip()]


def triple(uri: str, label: str) -> str | None:
    local = AREA_LOCAL.get(label)
    if local is None:
        return None
    return f"  <{uri}> mla:ml_area ml:{local} ."


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", default=str(DEFAULT_CSV))
    parser.add_argument("--out", help="Output .ru path. Defaults to a dated file in sparql/update/.")
    args = parser.parse_args()

    csv_path = Path(args.csv)
    if not csv_path.exists():
        raise SystemExit(f"Report CSV not found: {csv_path}")

    deletes: list[str] = []
    inserts: list[str] = []
    unknown: list[str] = []
    articles = 0

    with csv_path.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            doi = (row.get("doi") or "").strip()
            if not doi:
                continue
            uri = article_uri(doi)
            row_added = split_labels(row.get("added"))
            row_removed = split_labels(row.get("removed"))
            if not row_added and not row_removed:
                continue
            articles += 1
            for label in row_removed:
                line = triple(uri, label)
                (deletes if line else unknown).append(line or f"{doi} -> removed:{label}")
            for label in row_added:
                line = triple(uri, label)
                (inserts if line else unknown).append(line or f"{doi} -> added:{label}")

    if unknown:
        raise SystemExit(
            "Unrecognised paradigm label(s) in report; expected "
            f"{sorted(AREA_LOCAL)}:\n  " + "\n  ".join(unknown[:10])
        )

    date_prefix = datetime.now().strftime("%Y_%m_%d")
    out_path = Path(args.out) if args.out else SPARQL_DIR / "update" / f"{date_prefix}_reclassify_ml_areas.ru"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    parts: list[str] = [
        "PREFIX mla: <http://example.com/ml-articles/>",
        "PREFIX ml:  <http://h-da.de/ml-ontology/>",
        "",
        f"# Reclassified ml_area assignments for {articles} article(s).",
        "# Generated from article-retrieval/reclassify_changes.csv by",
        "# ontology/sparql/generate_reclassify_update.py.",
        "# Surgical and idempotent: DELETE removed areas, INSERT added areas.",
        "",
    ]
    if deletes:
        parts += ["DELETE DATA {", *deletes, "} ;", ""]
    if inserts:
        parts += ["INSERT DATA {", *inserts, "}", ""]

    out_path.write_text("\n".join(parts), encoding="utf-8")

    print(f"Articles updated:   {articles}")
    print(f"DELETE triples:     {len(deletes)}")
    print(f"INSERT triples:     {len(inserts)}")
    print(f"Update written to:  {out_path}")


if __name__ == "__main__":
    main()
