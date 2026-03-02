from __future__ import annotations

from functools import lru_cache
from typing import Any
import logging

import numpy as np
from sentence_transformers import SentenceTransformer

from app.postgres import get_postgres_connection
from app.settings import settings

logger = logging.getLogger("uvicorn.error")

ABSTRACT_WEIGHT = 0.7
TITLE_WEIGHT = 0.3


@lru_cache(maxsize=1)
def _get_embedding_model() -> SentenceTransformer:
    return SentenceTransformer(settings.embedding_model_name)


def _to_pgvector_literal(vector: np.ndarray) -> str:
    return "[" + ",".join(format(float(x), ".8g") for x in vector) + "]"


def _fetch_distances(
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


def _score_doi(
    doi: str,
    abstract_distances: dict[str, float],
    title_distances: dict[str, float],
) -> float | None:
    abs_d = abstract_distances.get(doi)
    title_d = title_distances.get(doi)

    if abs_d is None and title_d is None:
        return None
    if abs_d is None:
        return title_d
    if title_d is None:
        return abs_d

    return (ABSTRACT_WEIGHT * abs_d) + (TITLE_WEIGHT * title_d)


def rank_articles_by_problem_text(
    articles: list[dict[str, Any]],
    problem_text: str | None,
) -> list[dict[str, Any]]:
    text = (problem_text or "").strip()
    if not text or not articles:
        return articles

    dois = [str(a.get("doi")) for a in articles if a.get("doi")]
    if not dois:
        return articles

    try:
        query_vector = _get_embedding_model().encode(
            text,
            convert_to_numpy=True,
            normalize_embeddings=False,
        )
        query_vector = np.asarray(query_vector, dtype=np.float32).reshape(-1)

        query_vector_literal = _to_pgvector_literal(query_vector)
        abstract_distances = _fetch_distances("abstract_embeddings", dois, query_vector_literal)
        title_distances = _fetch_distances("title_embeddings", dois, query_vector_literal)

        indexed = list(enumerate(articles))

        def sort_key(item: tuple[int, dict[str, Any]]) -> tuple[int, float, int]:
            idx, article = item
            doi = str(article.get("doi") or "")
            score = _score_doi(doi, abstract_distances, title_distances)
            if score is None:
                return (1, float("inf"), idx)
            return (0, score, idx)

        ranked = [article for _, article in sorted(indexed, key=sort_key)]
        return ranked
    except Exception as exc:
        logger.warning("Failed to rank articles by embedding similarity: %s", exc)
        return articles
