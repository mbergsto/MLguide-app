# Postgres queries for article embeddings and abstracts.

from __future__ import annotations

from app.persistence.postgres import get_postgres_connection


def fetch_distances(
    table_name: str,
    dois: list[str],
    query_vector_literal: str,
) -> dict[str, float]:
    if not dois:
        return {}

    sql = f"""
    SELECT doi, (embedding <=> %s::vector) AS distance
    FROM {table_name}
    WHERE doi = ANY(%s::text[])
    """

    with get_postgres_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (query_vector_literal, dois))
            rows = cur.fetchall() or []

    return {
        str(row["doi"]): float(row["distance"])
        for row in rows
        if row.get("doi") is not None and row.get("distance") is not None
    }


def fetch_abstracts(dois: list[str]) -> dict[str, str]:
    if not dois:
        return {}

    sql = """
    SELECT doi, abstract_text
    FROM article_abstracts
    WHERE doi = ANY(%s::text[])
    """

    with get_postgres_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (dois,))
            rows = cur.fetchall() or []

    return {
        str(row["doi"]): str(row["abstract_text"])
        for row in rows
        if row.get("doi") is not None and row.get("abstract_text")
    }
