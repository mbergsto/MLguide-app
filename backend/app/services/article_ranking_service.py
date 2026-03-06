from __future__ import annotations

from collections import Counter
from functools import lru_cache
from typing import Any
import logging
import hashlib
import json
import time

import numpy as np
from sentence_transformers import SentenceTransformer, CrossEncoder

from app.postgres import get_postgres_connection
from app.settings import settings

logger = logging.getLogger("uvicorn.error")

_cross_encoder_rerank_cache: dict[str, tuple[float, list[dict[str, Any]]]] = {}


@lru_cache(maxsize=1)
def _get_embedding_model() -> SentenceTransformer:
    return SentenceTransformer(settings.embedding_model_name)


@lru_cache(maxsize=1)
def _get_cross_encoder_model() -> CrossEncoder:
    return CrossEncoder(settings.cross_encoder_model_name)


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


def _fetch_abstracts(dois: list[str]) -> dict[str, str]:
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

    return (settings.ranking_abstract_weight * abs_d) + (settings.ranking_title_weight * title_d)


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


def compute_similarity_method_signals(
    article_method_rows: list[dict[str, Any]],
    problem_text: str | None,
    top_k: int | None = None,
) -> dict[str, Any]:
    text = (problem_text or "").strip()
    if not text or not article_method_rows:
        return {
            "top_articles": [],
            "method_mentions": [],
            "approach_counts": [],
            "approach_count_map": {},
        }

    articles_by_doi: dict[str, dict[str, Any]] = {}
    for row in article_method_rows:
        doi = str(row.get("doi") or "").strip()
        if not doi or doi in articles_by_doi:
            continue
        articles_by_doi[doi] = {
            "article": row.get("article"),
            "doi": doi,
            "label": row.get("articleLabel"),
        }

    top_k_effective = top_k if top_k is not None else settings.ranking_similarity_top_k
    ranked_articles = rank_articles_by_problem_text(list(articles_by_doi.values()), text)
    top_articles = ranked_articles[:top_k_effective]
    top_dois = {str(a.get("doi") or "") for a in top_articles}

    mentions: list[dict[str, Any]] = []
    approach_counter: Counter[str] = Counter()
    approach_labels: dict[str, str] = {}

    for row in article_method_rows:
        doi = str(row.get("doi") or "").strip()
        if not doi or doi not in top_dois:
            continue

        approach = str(row.get("approach") or "").strip()
        if approach:
            approach_counter[approach] += 1
            if row.get("approachLabel"):
                approach_labels[approach] = str(row.get("approachLabel"))

        mentions.append(
            {
                "article": row.get("article"),
                "doi": doi,
                "articleLabel": row.get("articleLabel"),
                "method": row.get("method"),
                "methodLabel": row.get("methodLabel"),
                "approach": row.get("approach"),
                "approachLabel": row.get("approachLabel"),
            }
        )

    approach_counts = [
        {
            "approach": approach,
            "approachLabel": approach_labels.get(approach),
            "mentions": count,
        }
        for approach, count in approach_counter.most_common()
    ]

    return {
        "top_articles": top_articles,
        "method_mentions": mentions,
        "approach_counts": approach_counts,
        "approach_count_map": dict(approach_counter),
    }


def apply_similarity_pre_ranking(
    recommendation_rows: list[dict[str, Any]],
    approach_count_map: dict[str, int],
) -> list[dict[str, Any]]:
    if not recommendation_rows or not approach_count_map:
        return recommendation_rows

    indexed = list(enumerate(recommendation_rows))

    def sort_key(item: tuple[int, dict[str, Any]]) -> tuple[int, int]:
        idx, row = item
        approach = str(row.get("approach") or "").strip()
        mention_count = int(approach_count_map.get(approach, 0))
        return (-mention_count, idx)

    return [row for _, row in sorted(indexed, key=sort_key)]


def rerank_articles_by_cross_encoder(
    articles: list[dict[str, Any]],
    problem_text: str | None,
) -> list[dict[str, Any]]:
    text = (problem_text or "").strip()
    if not text or not articles:
        return articles

    try:
        dois = [str(a.get("doi") or "").strip() for a in articles if a.get("doi")]
        abstracts_by_doi = _fetch_abstracts(dois)

        pairs: list[tuple[str, str]] = []
        for article in articles:
            doi = str(article.get("doi") or "").strip()
            title = str(article.get("label") or "").strip()
            abstract = str(abstracts_by_doi.get(doi, "")).strip()

            if title and abstract:
                doc_text = f"{title}\n\n{abstract}"
            elif abstract:
                doc_text = abstract
            elif title:
                doc_text = title
            else:
                doc_text = doi

            max_chars = settings.ranking_cross_encoder_max_doc_chars
            if len(doc_text) > max_chars:
                doc_text = doc_text[:max_chars]

            pairs.append((text, doc_text))

        scores = _get_cross_encoder_model().predict(pairs)
        indexed = list(enumerate(articles))

        def sort_key(item: tuple[int, dict[str, Any]]) -> tuple[float, int]:
            idx, _article = item
            score = float(scores[idx]) if idx < len(scores) else float("-inf")
            return (-score, idx)

        ranked = [article for _, article in sorted(indexed, key=sort_key)]
        return ranked
    except Exception as exc:
        logger.warning("Failed to rerank articles with cross-encoder: %s", exc)
        return articles


def _prune_cross_encoder_cache(now_ts: float) -> None:
    ttl = max(int(settings.ranking_cross_encoder_cache_ttl_seconds), 1)
    max_entries = max(int(settings.ranking_cross_encoder_cache_max_entries), 1)

    expired = [
        key
        for key, (created_ts, _value) in _cross_encoder_rerank_cache.items()
        if (now_ts - created_ts) > ttl
    ]
    for key in expired:
        _cross_encoder_rerank_cache.pop(key, None)

    if len(_cross_encoder_rerank_cache) <= max_entries:
        return

    # Drop oldest entries if cache still exceeds cap.
    ordered = sorted(_cross_encoder_rerank_cache.items(), key=lambda item: item[1][0])
    overflow = len(_cross_encoder_rerank_cache) - max_entries
    for idx in range(overflow):
        _cross_encoder_rerank_cache.pop(ordered[idx][0], None)


def _cross_encoder_cache_key(
    articles: list[dict[str, Any]],
    problem_text: str,
) -> str:
    payload = {
        "problem_text": problem_text,
        "articles": [
            {
                "doi": str(article.get("doi") or ""),
                "label": str(article.get("label") or ""),
            }
            for article in articles
        ],
    }
    digest = hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    return digest


def get_cached_cross_encoder_rerank(
    articles: list[dict[str, Any]],
    problem_text: str | None,
) -> list[dict[str, Any]]:
    text = (problem_text or "").strip()
    if not text or not articles:
        return articles

    now_ts = time.time()
    _prune_cross_encoder_cache(now_ts)

    cache_key = _cross_encoder_cache_key(articles, text)
    cached = _cross_encoder_rerank_cache.get(cache_key)
    if cached is not None:
        return cached[1]

    reranked = rerank_articles_by_cross_encoder(articles, text)
    _cross_encoder_rerank_cache[cache_key] = (now_ts, reranked)
    return reranked
