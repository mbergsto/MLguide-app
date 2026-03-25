from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

import psycopg

ROOT = Path(__file__).resolve().parent.parent.parent # to get to the project root
ENV_FILES = [
    ROOT / ".env", 
]

INSERT_IF_NEW_SQL = """
INSERT INTO article_abstracts (doi, abstract_text)
VALUES (%s, %s)
ON CONFLICT (doi) DO NOTHING
RETURNING doi;
"""

EXISTING_ARTICLE_DOIS_SQL = """
SELECT doi
FROM article_abstracts
WHERE doi = ANY(%s);
"""

CREATE_SKIPPED_ARTICLES_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS skipped_articles (
    doi TEXT PRIMARY KEY,
    query_id TEXT,
    reason TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
"""

SKIPPED_ARTICLE_EXISTS_SQL = """
SELECT 1
FROM skipped_articles
WHERE doi = %s
LIMIT 1;
"""

INSERT_SKIPPED_ARTICLE_IF_NEW_SQL = """
INSERT INTO skipped_articles (doi, query_id, reason)
VALUES (%s, %s, %s)
ON CONFLICT (doi) DO NOTHING
RETURNING doi;
"""

UPSERT_TITLE_EMBEDDING_SQL = """
INSERT INTO title_embeddings (doi, embedding)
VALUES (%s, %s::vector)
ON CONFLICT (doi) DO UPDATE
SET embedding = EXCLUDED.embedding;
"""

UPSERT_ABSTRACT_EMBEDDING_SQL = """
INSERT INTO abstract_embeddings (doi, embedding)
VALUES (%s, %s::vector)
ON CONFLICT (doi) DO UPDATE
SET embedding = EXCLUDED.embedding;
"""


def load_database_url() -> str:
    value = os.getenv("DATABASE_URL")
    if value:
        return value

    for env_file in ENV_FILES:
        if not env_file.exists():
            continue
        for raw in env_file.read_text(encoding="utf-8").splitlines():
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


def load_embedding_model_name() -> str:
    value = os.getenv("EMBEDDING_MODEL_NAME")
    if value:
        return value

    for env_file in ENV_FILES:
        if not env_file.exists():
            continue
        for raw in env_file.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, env_value = line.split("=", 1)
            if key.strip() == "EMBEDDING_MODEL_NAME":
                clean = env_value.strip().strip('"').strip("'")
                if clean:
                    return clean

    return "sentence-transformers/all-mpnet-base-v2"


def to_pgvector_literal(values: list[float]) -> str:
    return "[" + ",".join(format(float(value), ".8g") for value in values) + "]"


class PostgresDBService:
    def __init__(self, database_url: str | None = None) -> None:
        self._database_url = database_url or load_database_url()
        self._conn: psycopg.Connection | None = None

    def __enter__(self) -> "PostgresDBService":
        self._conn = psycopg.connect(self._database_url, autocommit=True)
        self._ensure_supporting_tables()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if self._conn is None:
            return
        self._conn.close()
        self._conn = None

    def _ensure_supporting_tables(self) -> None:
        if self._conn is None:
            raise RuntimeError("PostgresDBService must be used as a context manager")

        with self._conn.cursor() as cur:
            cur.execute(CREATE_SKIPPED_ARTICLES_TABLE_SQL)

    def existing_article_dois(self, dois: list[str], batch_size: int = 1000) -> set[str]:
        if self._conn is None:
            raise RuntimeError("PostgresDBService must be used as a context manager")

        normalized_dois = []
        seen_dois = set()
        for doi in dois:
            norm_doi = normalize_text(doi)
            if norm_doi and norm_doi not in seen_dois:
                normalized_dois.append(norm_doi)
                seen_dois.add(norm_doi)

        if not normalized_dois:
            return set()

        existing_dois = set()
        with self._conn.cursor() as cur:
            for start in range(0, len(normalized_dois), batch_size):
                batch = normalized_dois[start:start + batch_size]
                cur.execute(EXISTING_ARTICLE_DOIS_SQL, (batch,))
                existing_dois.update(row[0] for row in cur.fetchall())

        return existing_dois

    def article_exists(self, doi: Optional[str]) -> bool:
        norm_doi = normalize_text(doi)
        if not norm_doi:
            return False

        return norm_doi in self.existing_article_dois([norm_doi])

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

    def skipped_article_exists(self, doi: Optional[str]) -> bool:
        if self._conn is None:
            raise RuntimeError("PostgresDBService must be used as a context manager")

        norm_doi = normalize_text(doi)
        if not norm_doi:
            return False

        with self._conn.cursor() as cur:
            cur.execute(SKIPPED_ARTICLE_EXISTS_SQL, (norm_doi,))
            row = cur.fetchone()

        return row is not None

    def insert_skipped_article_if_new(
        self,
        doi: Optional[str],
        query_id: Optional[str],
        reason: Optional[str],
    ) -> bool:
        if self._conn is None:
            raise RuntimeError("PostgresDBService must be used as a context manager")

        norm_doi = normalize_text(doi)
        norm_query_id = normalize_text(query_id)
        norm_reason = normalize_text(reason)
        if not norm_doi or not norm_reason:
            return False

        with self._conn.cursor() as cur:
            cur.execute(
                INSERT_SKIPPED_ARTICLE_IF_NEW_SQL,
                (norm_doi, norm_query_id or None, norm_reason),
            )
            row = cur.fetchone()

        return row is not None

    def upsert_title_embedding(self, doi: Optional[str], embedding: list[float]) -> None:
        if self._conn is None:
            raise RuntimeError("PostgresDBService must be used as a context manager")

        norm_doi = normalize_text(doi)
        if not norm_doi or not embedding:
            return

        with self._conn.cursor() as cur:
            cur.execute(UPSERT_TITLE_EMBEDDING_SQL, (norm_doi, to_pgvector_literal(embedding)))

    def upsert_abstract_embedding(self, doi: Optional[str], embedding: list[float]) -> None:
        if self._conn is None:
            raise RuntimeError("PostgresDBService must be used as a context manager")

        norm_doi = normalize_text(doi)
        if not norm_doi or not embedding:
            return

        with self._conn.cursor() as cur:
            cur.execute(UPSERT_ABSTRACT_EMBEDDING_SQL, (norm_doi, to_pgvector_literal(embedding)))
