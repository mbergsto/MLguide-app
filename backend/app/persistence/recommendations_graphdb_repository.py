# GraphDB queries for recommendations and method details.

from __future__ import annotations

from typing import Any

from app.persistence.graphdb import GraphDBClient
from app.schemas.recommendations import RecommendationDetailsRequest, RecommendationRequest
from app.services.recommendation_queries import (
    build_details_articles_query,
    build_details_context_query,
    build_details_matches_query,
    build_recommendation_query,
    build_similarity_articles_methods_query,
)


def select_recommendations(
    db: GraphDBClient,
    req: RecommendationRequest,
    include_limit: bool = True,
) -> dict[str, Any]:
    return db.select(build_recommendation_query(req, include_limit=include_limit))


def select_similarity_articles_methods(
    db: GraphDBClient,
    req: RecommendationRequest,
) -> dict[str, Any]:
    return db.select(build_similarity_articles_methods_query(req))


def select_details_context(
    db: GraphDBClient,
    req: RecommendationDetailsRequest,
) -> dict[str, Any]:
    return db.select(build_details_context_query(req))


def select_details_matches(
    db: GraphDBClient,
    req: RecommendationDetailsRequest,
) -> dict[str, Any]:
    return db.select(build_details_matches_query(req))


def select_details_articles(
    db: GraphDBClient,
    req: RecommendationDetailsRequest,
) -> dict[str, Any]:
    return db.select(build_details_articles_query(req))
