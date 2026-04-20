import requests
from requests.exceptions import Timeout, ReadTimeout
from fastapi import APIRouter, Depends, HTTPException

from app.dependencies import get_graphdb
from app.graphdb import GraphDBClient
from app.schemas.recommendations import RecommendationDetailsRequest, RecommendationRequest
from app.services.recommendation_service import (
    build_recommendation_query,
    build_details_articles_query,
    build_details_context_query,
    build_details_matches_query,
    build_similarity_articles_methods_query,
)
from app.services.article_ranking_service import (
    rank_articles_by_problem_text,
    compute_similarity_method_signals,
    apply_similarity_pre_ranking,
    get_cached_cross_encoder_rerank,
)
from app.services.feedback_service import apply_feedback_boost, get_smoothed_feedback_score_map
from app.services.sparql_results import bindings_to_rows

import uuid
import logging
logger = logging.getLogger("uvicorn.error") 

router = APIRouter()


def _apply_method_feedback_boost(rows: list[dict]) -> list[dict]:
    try:
        approach_iris = [
            str(row.get("approach") or "").strip()
            for row in rows
            if row.get("approach")
        ]
        feedback_scores = get_smoothed_feedback_score_map(approach_iris)
        return apply_feedback_boost(rows, feedback_scores)
    except Exception as exc:
        logger.warning("Failed feedback ranking boost in /recommendations: %s", exc)
        return rows


@router.post("")
def recommend(req: RecommendationRequest, db: GraphDBClient = Depends(get_graphdb)):
    try:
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
            feedback_ranked_rows = _apply_method_feedback_boost(pre_ranked_rows)
            return feedback_ranked_rows[: req.max_results]
        except Exception as exc:
            logger.warning("Failed similarity pre-ranking in /recommendations: %s", exc)
            return _apply_method_feedback_boost(recommendation_rows)[: req.max_results]
    except requests.HTTPError as e:
        raise HTTPException(status_code=502, detail=f"GraphDB error: {e.response.text}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/debug/similarity-pre-ranking")
def debug_similarity_pre_ranking(
    req: RecommendationRequest, db: GraphDBClient = Depends(get_graphdb)
):
    try:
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
    except requests.HTTPError as e:
        raise HTTPException(status_code=502, detail=f"GraphDB error: {e.response.text}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/details")
def details(req: RecommendationDetailsRequest, db: GraphDBClient = Depends(get_graphdb)):
    rid = str(uuid.uuid4())[:8]
    try:
        logger.info("details rid=%s running matches query", rid)

        raw_context = db.select(build_details_context_query(req))
        context_rows = bindings_to_rows(raw_context)
        context_row = context_rows[0] if context_rows else {}
        description = context_row.get("description")
        see_also = context_row.get("seeAlso")

        raw_matches = None
        if req.performance_prefs or req.task_iri:
            raw_matches = db.select(build_details_matches_query(req))
        else:
            raw_matches = {"results": {"bindings": []}}  # empty matches if no performance/task prefs

        matches_rows = bindings_to_rows(raw_matches)

        performance = {}
        tasks = {}

        for r in matches_rows:
            if r.get("perf"):
                performance[r["perf"]] = r.get("perfLabel") or r["perf"]
            if r.get("task"):
                tasks[r["task"]] = r.get("taskLabel") or r["task"]

        return {
            "approachIri": req.approach_iri,
            "context": {
                "description": description,
                "seeAlso": see_also,
            },
            "matches": {
                "performance": [{"iri": iri, "label": label} for iri, label in performance.items()],
                "tasks": [{"iri": iri, "label": label} for iri, label in tasks.items()],
            },
        }
    except (Timeout, ReadTimeout):
        logger.exception("GraphDB timeout in /details rid=%s", rid)
        raise HTTPException(status_code=504, detail="GraphDB query timed out")

    except requests.HTTPError as e:
        logger.exception("GraphDB HTTPError in /details rid=%s", rid)
        raise HTTPException(status_code=502, detail=f"GraphDB error: {e.response.text}")

    except Exception as e:
        logger.exception("Unhandled error in /details rid=%s", rid)
        raise HTTPException(status_code=500, detail=f"{type(e).__name__}: {e}")


@router.post("/details/ranked-articles")
def details_ranked_articles(
    req: RecommendationDetailsRequest, db: GraphDBClient = Depends(get_graphdb)
):
    rid = str(uuid.uuid4())[:8]
    try:
        logger.info("details/ranked-articles rid=%s running articles query", rid)
        raw_articles = db.select(build_details_articles_query(req))
        articles = bindings_to_rows(raw_articles)
        article_items = [
            {"article": a.get("article"), "doi": a.get("doi"), "label": a.get("label")}
            for a in articles
            if a.get("doi")
        ]
        originally_ranked = rank_articles_by_problem_text(article_items, req.problem_text)
        text = (req.problem_text or "").strip()
        if not text:
            return originally_ranked[:10]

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

            indexed = list(enumerate(originally_ranked))

            def sort_key(item: tuple[int, dict[str, str | None]]) -> tuple[int, int]:
                original_idx, article = item
                doi = str(article.get("doi") or "")
                if doi in cross_rank:
                    return (0, int(cross_rank[doi]))
                return (1, original_idx)

            merged_ranked = [article for _, article in sorted(indexed, key=sort_key)]
            return merged_ranked[:10]
        except Exception as exc:
            logger.warning(
                "Failed cross-encoder merge ranking in /details/ranked-articles rid=%s: %s",
                rid,
                exc,
            )
            return originally_ranked[:10]
    except (Timeout, ReadTimeout):
        logger.exception("GraphDB timeout in /details/ranked-articles rid=%s", rid)
        raise HTTPException(status_code=504, detail="GraphDB query timed out")
    except requests.HTTPError as e:
        logger.exception("GraphDB HTTPError in /details/ranked-articles rid=%s", rid)
        raise HTTPException(status_code=502, detail=f"GraphDB error: {e.response.text}")
    except Exception as e:
        logger.exception("Unhandled error in /details/ranked-articles rid=%s", rid)
        raise HTTPException(status_code=500, detail=f"{type(e).__name__}: {e}")
