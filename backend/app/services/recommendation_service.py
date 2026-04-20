from __future__ import annotations

import logging
from typing import Any

from app.persistence.graphdb import GraphDBClient
from app.schemas.recommendations import RecommendationDetailsRequest, RecommendationRequest
from app.services.article_ranking_service import (
    apply_similarity_pre_ranking,
    compute_similarity_method_signals,
    get_cached_cross_encoder_rerank,
    rank_articles_by_problem_text,
)
from app.services.feedback_service import apply_feedback_boost, get_smoothed_feedback_score_map
from app.services.recommendation_queries import (
    build_details_articles_query,
    build_details_context_query,
    build_details_matches_query,
    build_recommendation_query,
    build_similarity_articles_methods_query,
)
from app.services.sparql_results import bindings_to_rows

logger = logging.getLogger("uvicorn.error")


def _apply_method_feedback_boost(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    try:
        approach_iris = [
            str(row.get("approach") or "").strip()
            for row in rows
            if row.get("approach")
        ]
        feedback_scores = get_smoothed_feedback_score_map(approach_iris)
        return apply_feedback_boost(rows, feedback_scores)
    except Exception as exc:
        logger.warning("Failed feedback ranking boost: %s", exc)
        return rows


def get_recommendations(db: GraphDBClient, req: RecommendationRequest) -> list[dict[str, Any]]:
    text = (req.problem_text or "").strip()
    recommendation_rows = bindings_to_rows(
        db.select(build_recommendation_query(req, include_limit=not bool(text)))
    )
    if not text:
        return _apply_method_feedback_boost(recommendation_rows)

    try:
        raw_similarity_rows = db.select(build_similarity_articles_methods_query(req))
        similarity_rows = bindings_to_rows(raw_similarity_rows)
        signals = compute_similarity_method_signals(similarity_rows, text)
        pre_ranked_rows = apply_similarity_pre_ranking(
            recommendation_rows,
            signals.get("approach_score_map", {}),
            signals.get("approach_count_map", {}),
        )
        return _apply_method_feedback_boost(pre_ranked_rows)[: req.max_results]
    except Exception as exc:
        logger.warning("Failed similarity pre-ranking: %s", exc)
        return _apply_method_feedback_boost(recommendation_rows)[: req.max_results]


def get_similarity_debug(db: GraphDBClient, req: RecommendationRequest) -> dict[str, Any]:
    text = (req.problem_text or "").strip()
    if not text:
        return {
            "topArticles": [],
            "methodMentions": [],
            "approachMentionCounts": [],
            "crossEncoderTopArticles": [],
        }

    raw_similarity_rows = db.select(build_similarity_articles_methods_query(req))
    similarity_rows = bindings_to_rows(raw_similarity_rows)
    signals = compute_similarity_method_signals(similarity_rows, text)
    cross_encoder_top_articles = get_cached_cross_encoder_rerank(
        signals.get("top_articles", []),
        text,
    )
    return {
        "topArticles": signals.get("top_articles", []),
        "methodMentions": signals.get("method_mentions", []),
        "approachMentionCounts": signals.get("approach_counts", []),
        "crossEncoderTopArticles": cross_encoder_top_articles,
    }


def get_method_details(db: GraphDBClient, req: RecommendationDetailsRequest) -> dict[str, Any]:
    raw_context = db.select(build_details_context_query(req))
    context_rows = bindings_to_rows(raw_context)
    context_row = context_rows[0] if context_rows else {}

    if req.performance_prefs or req.task_iri:
        raw_matches = db.select(build_details_matches_query(req))
    else:
        raw_matches = {"results": {"bindings": []}}

    performance: dict[str, str] = {}
    tasks: dict[str, str] = {}
    for row in bindings_to_rows(raw_matches):
        if row.get("perf"):
            performance[row["perf"]] = row.get("perfLabel") or row["perf"]
        if row.get("task"):
            tasks[row["task"]] = row.get("taskLabel") or row["task"]

    return {
        "approachIri": req.approach_iri,
        "context": {
            "description": context_row.get("description"),
            "seeAlso": context_row.get("seeAlso"),
        },
        "matches": {
            "performance": [{"iri": iri, "label": label} for iri, label in performance.items()],
            "tasks": [{"iri": iri, "label": label} for iri, label in tasks.items()],
        },
    }


def get_ranked_articles(db: GraphDBClient, req: RecommendationDetailsRequest) -> list[dict[str, Any]]:
    raw_articles = db.select(build_details_articles_query(req))
    articles = bindings_to_rows(raw_articles)
    article_items = [
        {"article": article.get("article"), "doi": article.get("doi"), "label": article.get("label")}
        for article in articles
        if article.get("doi")
    ]
    ranked_articles = rank_articles_by_problem_text(article_items, req.problem_text)
    text = (req.problem_text or "").strip()
    if not text:
        return ranked_articles[:10]

    try:
        raw_similarity_rows = db.select(build_similarity_articles_methods_query(req))
        similarity_rows = bindings_to_rows(raw_similarity_rows)
        signals = compute_similarity_method_signals(similarity_rows, text)
        cross_reranked_top50 = get_cached_cross_encoder_rerank(
            signals.get("top_articles", []),
            text,
        )
        cross_rank = {
            str(row.get("doi") or ""): idx
            for idx, row in enumerate(cross_reranked_top50)
            if row.get("doi")
        }

        indexed = list(enumerate(ranked_articles))

        def sort_key(item: tuple[int, dict[str, Any]]) -> tuple[int, int]:
            original_idx, article = item
            doi = str(article.get("doi") or "")
            if doi in cross_rank:
                return (0, int(cross_rank[doi]))
            return (1, original_idx)

        return [article for _, article in sorted(indexed, key=sort_key)][:10]
    except Exception as exc:
        logger.warning("Failed cross-encoder merge ranking: %s", exc)
        return ranked_articles[:10]
