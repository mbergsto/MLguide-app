from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from db_services.graphd_service import GraphDBService, normalize_text

# Config

# True -> build TTL and write local file, but do not upload
# False -> upload to GraphDB
DRY_RUN = False

# If None, automatically pick the latest abstracts/<timestamp>/ directory
METHODS_CSV_PATH = None
PARADIGM_CSV_PATH = None


def resolve_latest_csv(filename: str) -> Path:
    abstracts_dir = ROOT / "abstracts"

    if not abstracts_dir.exists():
        raise FileNotFoundError(f"Abstracts directory not found: {abstracts_dir}")

    candidates = sorted(
        abstracts_dir.glob(f"*/{filename}"),
        key=lambda p: p.parent.name,
    )

    if not candidates:
        raise FileNotFoundError(f"No {filename} found under {abstracts_dir}")

    return candidates[-1]


def load_rows_by_doi(csv_path: Path, required_columns: set[str]) -> dict[str, dict[str, str]]:
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)

        if not reader.fieldnames or not required_columns.issubset(set(reader.fieldnames)):
            raise ValueError(
                f"CSV must contain columns {sorted(required_columns)}. "
                f"Found: {reader.fieldnames}"
            )

        rows_by_doi: dict[str, dict[str, str]] = {}
        for row in reader:
            doi = normalize_text(row.get("doi"))
            if not doi:
                continue
            rows_by_doi[doi] = row

    return rows_by_doi


def merge_article_rows(
    methods_rows: dict[str, dict[str, str]],
    paradigm_rows: dict[str, dict[str, str]],
) -> list[dict[str, str]]:
    merged_rows: list[dict[str, str]] = []

    for doi, method_row in methods_rows.items():
        merged = dict(method_row)
        paradigm_row = paradigm_rows.get(doi, {})
        if paradigm_row:
            merged["ml_paradigm"] = paradigm_row.get("ml_paradigm", "")
        else:
            merged["ml_paradigm"] = ""
        merged_rows.append(merged)

    return merged_rows


def main() -> None:
    methods_csv_path = (
        Path(METHODS_CSV_PATH).resolve()
        if METHODS_CSV_PATH
        else resolve_latest_csv("abstracts_with_ml_methods.csv")
    )
    paradigm_csv_path = (
        Path(PARADIGM_CSV_PATH).resolve()
        if PARADIGM_CSV_PATH
        else resolve_latest_csv("abstracts_with_ml_paradigm.csv")
    )

    if methods_csv_path.parent != paradigm_csv_path.parent:
        raise ValueError(
            "Methods and paradigm CSV files must come from the same abstracts batch directory. "
            f"Got: {methods_csv_path.parent} and {paradigm_csv_path.parent}"
        )

    methods_rows = load_rows_by_doi(
        methods_csv_path,
        required_columns={"doi", "title", "ml_methods_regex"},
    )
    paradigm_rows = load_rows_by_doi(
        paradigm_csv_path,
        required_columns={"doi", "ml_paradigm"},
    )

    merged_rows = merge_article_rows(methods_rows, paradigm_rows)

    with GraphDBService() as db_service:
        ttl = db_service.build_turtle(merged_rows)

        out_ttl_path = methods_csv_path.parent / "out.ttl"
        out_ttl_path.write_text(ttl, encoding="utf-8")

        print(f"Methods CSV used: {methods_csv_path}")
        print(f"Paradigm CSV used: {paradigm_csv_path}")
        print(f"Articles prepared: {len(merged_rows)}")
        print(f"Wrote {out_ttl_path}")

        if DRY_RUN:
            print("Dry-run mode enabled: no data was uploaded to GraphDB.")
            return

        response = db_service.upload_turtle(ttl)
        print("Upload status:", response.status_code)
        if response.text.strip():
            print(response.text)


if __name__ == "__main__":
    main()
