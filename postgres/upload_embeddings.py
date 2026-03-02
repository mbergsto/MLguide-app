# Upload title and abstract embeddings into pgvector tables
# Assumes .env or environment variable contains DATABASE_URL for connecting to the database
# Assumes embeddings are in embeddings/ directory with expected .npy and .csv files

from __future__ import annotations

import argparse
import csv
import os
from pathlib import Path

import numpy as np
import psycopg

ROOT = Path(__file__).resolve().parent.parent
EMBEDDINGS_DIR = ROOT / "embeddings"
ENV_FILE = ROOT / ".env"

DATASETS = [
    ("title_embeddings", "title_embeddings.npy", "title_embedding_mapping.csv"),
    ("abstract_embeddings", "abstract_embeddings.npy", "abstract_embedding_mapping.csv"),
]

UPSERT_SQL = """
INSERT INTO {table} (doi, embedding)
VALUES (%s, %s::vector)
ON CONFLICT (doi) DO UPDATE
SET embedding = EXCLUDED.embedding,
    updated_at = now();
"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Upload embeddings to pgvector tables")
    parser.add_argument("--batch-size", type=int, default=200)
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


def load_mapping(path: Path) -> list[tuple[str, int]]:
    rows: list[tuple[str, int]] = []
    with path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            doi = (row.get("doi") or "").strip()
            idx = int((row.get("embedding_row") or "").strip())
            if doi and doi.lower() != "nan":
                rows.append((doi, idx))
    return rows


def vector_literal(vec: np.ndarray) -> str:
    return "[" + ",".join(format(float(x), ".8g") for x in vec) + "]"


def chunks(items: list[tuple[str, int]], size: int):
    for i in range(0, len(items), size):
        yield items[i : i + size]


def upload_one(conn: psycopg.Connection, table: str, embeddings_file: str, mapping_file: str, batch_size: int) -> None:
    embeddings = np.load(EMBEDDINGS_DIR / embeddings_file)
    mapping = load_mapping(EMBEDDINGS_DIR / mapping_file)

    if embeddings.ndim != 2 or embeddings.shape[1] != 768:
        raise ValueError(f"Unexpected embedding shape for {embeddings_file}: {embeddings.shape}")

    valid = [(doi, idx) for doi, idx in mapping if 0 <= idx < len(embeddings)]
    print(f"[{table}] rows: {len(valid)} (from {len(mapping)} mapping rows)")

    sql = UPSERT_SQL.format(table=table)
    done = 0

    with conn.cursor() as cur:
        for batch in chunks(valid, batch_size):
            cur.executemany(sql, [(doi, vector_literal(embeddings[idx])) for doi, idx in batch])
            conn.commit()
            done += len(batch)
            if done % (batch_size * 10) == 0 or done == len(valid):
                print(f"[{table}] upserted {done}/{len(valid)}")


def main() -> None:
    args = parse_args()
    if args.batch_size <= 0:
        raise ValueError("--batch-size must be > 0")

    database_url = load_database_url()
    with psycopg.connect(database_url) as conn:
        for table, emb_file, map_file in DATASETS:
            upload_one(conn, table, emb_file, map_file, args.batch_size)

    print("Done")


if __name__ == "__main__":
    main()
