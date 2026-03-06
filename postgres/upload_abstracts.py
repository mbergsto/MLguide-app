from __future__ import annotations

import argparse
import csv
import os
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parent.parent
POSTGRES_DIR = ROOT / "postgres"
DATASET_PATH = POSTGRES_DIR / "ml_articles_dataset.csv"
ENV_FILE = ROOT / ".env"

UPSERT_SQL = """
INSERT INTO article_abstracts (doi, abstract_text)
VALUES (%s, %s)
ON CONFLICT (doi) DO UPDATE
SET abstract_text = EXCLUDED.abstract_text,
    updated_at = now();
"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Upload article abstracts to PostgreSQL")
    parser.add_argument("--batch-size", type=int, default=500)
    parser.add_argument(
        "--csv-path",
        type=Path,
        default=DATASET_PATH,
        help=f"Path to CSV file (default: {DATASET_PATH})",
    )
    return parser.parse_args()


def load_database_url() -> str:
    if os.getenv("DATABASE_URL"):
        return os.environ["DATABASE_URL"]

    if ENV_FILE.exists():
        for raw in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            if key.strip() == "DATABASE_URL":
                return value.strip().strip('"').strip("'")

    raise ValueError("DATABASE_URL not found in environment or .env")


def normalize_cell(value: str | None) -> str:
    text = (value or "").strip()
    if not text:
        return ""
    if text.lower() == "nan":
        return ""
    return text


def read_rows(csv_path: Path) -> list[tuple[str, str]]:
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    rows: list[tuple[str, str]] = []
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            raise ValueError(f"CSV file has no header row: {csv_path}")

        field_names = {name.strip().lower(): name for name in reader.fieldnames if name}
        doi_col = field_names.get("doi")
        abstract_col = field_names.get("clean_abs")

        if doi_col is None or abstract_col is None:
            raise ValueError("CSV must contain columns: doi, clean_abs")

        for row in reader:
            doi = normalize_cell(row.get(doi_col))
            abstract_text = normalize_cell(row.get(abstract_col))
            if not doi or not abstract_text:
                continue
            rows.append((doi, abstract_text))

    return rows


def chunks(items: list[tuple[str, str]], size: int):
    for i in range(0, len(items), size):
        yield items[i : i + size]


def main() -> None:
    args = parse_args()
    if args.batch_size <= 0:
        raise ValueError("--batch-size must be > 0")

    rows = read_rows(args.csv_path)
    print(f"Loaded {len(rows)} rows with doi + clean_abs")

    database_url = load_database_url()
    with psycopg.connect(database_url) as conn:
        with conn.cursor() as cur:
            done = 0
            for batch in chunks(rows, args.batch_size):
                cur.executemany(UPSERT_SQL, batch)
                conn.commit()
                done += len(batch)
                if done % (args.batch_size * 10) == 0 or done == len(rows):
                    print(f"[article_abstracts] upserted {done}/{len(rows)}")

    print("Done")


if __name__ == "__main__":
    main()

