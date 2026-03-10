from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from db_services.postgres_db_service import PostgresDBService

# Config

# True → check duplicates but DO NOT insert
# False → insert new rows
DRY_RUN = False

# If None, automatically pick the latest abstracts/<timestamp>/abstracts_with_ml_methods.csv
CSV_PATH = None


# Helpers

def normalize_text(value: str | None) -> str:
    return (value or "").strip()


def resolve_latest_csv() -> Path:
    abstracts_dir = ROOT / "abstracts"

    if not abstracts_dir.exists():
        raise FileNotFoundError(f"Abstracts directory not found: {abstracts_dir}")

    candidates = sorted(
        abstracts_dir.glob("*/abstracts_with_ml_methods.csv"),
        key=lambda p: p.parent.name,
    )

    if not candidates:
        raise FileNotFoundError(
            f"No abstracts_with_ml_methods.csv found under {abstracts_dir}"
        )

    return candidates[-1]


# Main

def main() -> None:

    if CSV_PATH:
        csv_path = Path(CSV_PATH).resolve()
    else:
        csv_path = resolve_latest_csv()

    if not csv_path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    scanned_rows = 0
    inserted_rows = 0
    existing_rows = 0
    skipped_missing_rows = 0

    with csv_path.open("r", encoding="utf-8", newline="") as f, PostgresDBService() as db_service:

        reader = csv.DictReader(f)

        required_columns = {"doi", "clean_abs"}
        if not reader.fieldnames or not required_columns.issubset(set(reader.fieldnames)):
            raise ValueError(
                f"CSV must contain columns {sorted(required_columns)}. "
                f"Found: {reader.fieldnames}"
            )

        for row in reader:

            scanned_rows += 1

            doi = normalize_text(row.get("doi"))
            abstract_text = normalize_text(row.get("clean_abs"))

            if not doi or not abstract_text:
                skipped_missing_rows += 1
                continue

            if db_service.article_exists(doi):
                existing_rows += 1
                continue

            if DRY_RUN:
                inserted = True
            else:
                inserted = db_service.insert_article_if_new(
                    doi=doi,
                    abstract_text=abstract_text,
                )

            if inserted:
                inserted_rows += 1
            else:
                existing_rows += 1

    print(f"CSV used: {csv_path}")
    print(f"Rows scanned: {scanned_rows}")
    print(f"Rows inserted: {inserted_rows}")
    print(f"Rows already existing: {existing_rows}")
    print(f"Rows skipped (missing DOI/abstract): {skipped_missing_rows}")

    if DRY_RUN:
        print("Dry-run mode enabled: no rows were written to DB.")


if __name__ == "__main__":
    main()