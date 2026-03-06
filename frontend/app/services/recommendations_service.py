from __future__ import annotations

from integrations.api import ApiClient, ApiConfig
from domain.models import (
    ArticleItem,
    RecommendationDetailsResponse,
    RecommendationRequest,
    RecommendationItem,
    Option,
)


def fetch_meta_options(cfg: ApiConfig) -> tuple[
    list[Option],
    list[Option],
    list[Option],
    list[Option],
]:
    with ApiClient(cfg) as client:
        return (
            client.meta.areas(),
            client.meta.tasks(),
            client.meta.dataset_types(),
            client.meta.performance(),
        )


def fetch_tasks(cfg: ApiConfig, area_iri: str | None = None) -> list[Option]:
    with ApiClient(cfg) as client:
        return client.meta.tasks(area_iri=area_iri)


def fetch_recommendations(cfg: ApiConfig, req: RecommendationRequest) -> list[RecommendationItem]:
    with ApiClient(cfg) as client:
        return client.recommendations.recommend(req)


def fetch_method_details(
    cfg: ApiConfig,
    req: RecommendationRequest,
    approach_iri: str,
) -> RecommendationDetailsResponse:
    with ApiClient(cfg) as client:
        return client.recommendations.details(req, approach_iri)


def fetch_method_ranked_articles(
    cfg: ApiConfig,
    req: RecommendationRequest,
    approach_iri: str,
) -> list[ArticleItem]:
    with ApiClient(cfg) as client:
        return client.recommendations.ranked_articles(req, approach_iri)


def fetch_similarity_pre_ranking_debug(
    cfg: ApiConfig,
    req: RecommendationRequest,
) -> dict:
    with ApiClient(cfg) as client:
        return client.recommendations.debug_similarity_pre_ranking(req)
