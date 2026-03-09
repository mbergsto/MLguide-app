from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

import psycopg

ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = ROOT / ".env"

INSERT_IF_NEW_SQL = """
INSERT INTO article_abstracts (doi, abstract_text)
VALUES (%s, %s)
ON CONFLICT (doi) DO NOTHING
RETURNING doi;
"""


def load_database_url() -> str:
    value = os.getenv("DATABASE_URL")
    if value:
        return value

    if ENV_FILE.exists():
        for raw in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, env_value = line.split("=", 1)
            if key.strip() == "DATABASE_URL":
                clean = env_value.strip().strip('"').strip("'")
                if clean:
                    return clean

    raise ValueError("DATABASE_URL not found in environment or .env")


def normalize_text(value: Optional[str]) -> str:
    return (value or "").strip()


class PostgresDBService:
    def __init__(self, database_url: str | None = None) -> None:
        self._database_url = database_url or load_database_url()
        self._conn: psycopg.Connection | None = None

    def __enter__(self) -> "PostgresDBService":
        self._conn = psycopg.connect(self._database_url, autocommit=True)
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if self._conn is None:
            return
        self._conn.close()
        self._conn = None

    def insert_article_if_new(self, doi: Optional[str], abstract_text: Optional[str]) -> bool:
        if self._conn is None:
            raise RuntimeError("PostgresDBService must be used as a context manager")

        norm_doi = normalize_text(doi)
        norm_abstract = normalize_text(abstract_text)
        if not norm_doi or not norm_abstract:
            return False

        with self._conn.cursor() as cur:
            cur.execute(INSERT_IF_NEW_SQL, (norm_doi, norm_abstract))
            row = cur.fetchone()
        return row is not None
