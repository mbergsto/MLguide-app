# Fetch recommendation data from the backend.

from __future__ import annotations

from collections.abc import Callable
from typing import TypeVar

from integrations.api import ApiClient, ApiConfig, ApiError
from models.models import (
    ArticleItem,
    RecommendationDetailsResponse,
    RecommendationRequest,
    RecommendationItem,
    Option,
)
from services.errors import ServiceError, api_error_message


T = TypeVar("T")


def _run_api(call: Callable[[], T], fallback: str) -> T:
    try:
        return call()
    except ApiError as exc:
        raise ServiceError(api_error_message(exc, fallback)) from exc


def fetch_meta_options(cfg: ApiConfig) -> tuple[
    list[Option],
    list[Option],
    list[Option],
    list[Option],
]:
    def call() -> tuple[list[Option], list[Option], list[Option], list[Option]]:
        with ApiClient(cfg) as client:
            return (
                client.meta.areas(),
                client.meta.tasks(),
                client.meta.dataset_types(),
                client.meta.performance(),
            )

    return _run_api(call, "Unable to load metadata")


def fetch_tasks(cfg: ApiConfig, area_iri: str | None = None) -> list[Option]:
    def call() -> list[Option]:
        with ApiClient(cfg) as client:
            return client.meta.tasks(area_iri=area_iri)

    return _run_api(call, "Unable to load tasks")


def fetch_recommendations(cfg: ApiConfig, req: RecommendationRequest) -> list[RecommendationItem]:
    def call() -> list[RecommendationItem]:
        with ApiClient(cfg) as client:
            return client.recommendations.recommend(req)

    return _run_api(call, "Unable to load recommendations")


def fetch_method_details(
    cfg: ApiConfig,
    req: RecommendationRequest,
    approach_iri: str,
) -> RecommendationDetailsResponse:
    def call() -> RecommendationDetailsResponse:
        with ApiClient(cfg) as client:
            return client.recommendations.details(req, approach_iri)

    return _run_api(call, "Unable to load method details")


def fetch_method_ranked_articles(
    cfg: ApiConfig,
    req: RecommendationRequest,
    approach_iri: str,
) -> list[ArticleItem]:
    def call() -> list[ArticleItem]:
        with ApiClient(cfg) as client:
            return client.recommendations.ranked_articles(req, approach_iri)

    return _run_api(call, "Unable to load ranked articles")


def fetch_similarity_pre_ranking_debug(
    cfg: ApiConfig,
    req: RecommendationRequest,
) -> dict:
    def call() -> dict:
        with ApiClient(cfg) as client:
            return client.recommendations.debug_similarity_pre_ranking(req)

    return _run_api(call, "Unable to load debug data")
