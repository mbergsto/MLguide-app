from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, TypeVar
from urllib.parse import quote

import httpx
from pydantic import BaseModel

from models.models import (
    ActivityEvent,
    ActivityEventCreate,
    MethodFeedback,
    MethodFeedbackCreate,
    ArticleItem,
    Option,
    RecommendationDetailsResponse,
    RecommendationRequest,
    RecommendationItem,
    SavedSearch,
    SavedSearchPayload,
    UserSession,
)
from config.config import settings

T = TypeVar("T")


@dataclass(frozen=True)
class ApiConfig:
    # Holds API base config
    base_url: str = settings.backend_url
    timeout_seconds: float = settings.timeout_seconds


class ApiError(Exception):
    # Custom error carrying status + body
    def __init__(self, message: str, status: int | None = None, body: Any = None):
        super().__init__(message)
        self.status = status
        self.body = body


def _parse_json_safe(res: httpx.Response) -> Any:
    # Safely parse JSON or fallback to raw text
    text = res.text
    if not text:
        return None
    try:
        return res.json()
    except Exception:
        return text


class ApiClient:
    # Main HTTP client wrapper
    def __init__(self, config: ApiConfig | None = None):
        # Initialize httpx client with config
        cfg = config or ApiConfig()
        self.config = cfg
        self._client = httpx.Client(
            base_url=cfg.base_url,
            timeout=cfg.timeout_seconds,
            headers={"Accept": "application/json"},
        )

    def close(self) -> None:
        # Close underlying HTTP client
        self._client.close()

    def __enter__(self) -> "ApiClient":
        # Context manager enter
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        # Context manager exit
        self.close()

    def _get(self, path: str) -> Any:
        # Perform GET request with error handling
        try:
            res = self._client.get(path)
        except Exception as e:
            raise ApiError(f"GET {path} failed (network error)") from e

        body = _parse_json_safe(res)
        if res.is_error:
            raise ApiError(f"GET {path} failed", res.status_code, body)
        return body

    def _post(self, path: str, payload: Any) -> Any:
        # Perform POST request with JSON payload
        try:
            res = self._client.post(
                path,
                json=payload,
                headers={"Content-Type": "application/json", "Accept": "application/json"},
            )
        except Exception as e:
            raise ApiError(f"POST {path} failed (network error)") from e

        body = _parse_json_safe(res)
        if res.is_error:
            raise ApiError(f"POST {path} failed", res.status_code, body)
        return body

    def _parse_model(self, model: type[T], data: Any) -> T:
        # Parse JSON into a Pydantic model
        if isinstance(model, type) and issubclass(model, BaseModel):
            return model.model_validate(data)  # type: ignore[return-value]
        return data  # type: ignore[return-value]

    def _parse_list(self, item_model: type[T], data: Any) -> list[T]:
        # Parse JSON array into typed list
        if not isinstance(data, list):
            raise ApiError("Expected a JSON array", body=data)
        if isinstance(item_model, type) and issubclass(item_model, BaseModel):
            return [item_model.model_validate(x) for x in data]  # type: ignore[misc]
        return data  # type: ignore[return-value]

    class Meta:
        # Wrapper for /meta endpoints
        def __init__(self, outer: "ApiClient"):
            self._ = outer

        def areas(self) -> list[Option]:
            # Fetch ML areas
            return self._._parse_list(Option, self._._get("/meta/areas"))

        def tasks(self, area_iri: str | None = None) -> list[Option]:
            # Fetch tasks
            path = "/meta/tasks"
            if area_iri:
                path = f"/meta/tasks?area_iri={quote(area_iri, safe='')}"
            return self._._parse_list(Option, self._._get(path))

        def dataset_types(self) -> list[Option]:
            # Fetch dataset enums
            return self._._parse_list(Option, self._._get("/meta/enums/dataset-types"))

        def performance(self) -> list[Option]:
            # Fetch performance enums
            return self._._parse_list(Option, self._._get("/meta/enums/performance"))

    class Recommendations:
        # Wrapper for recommendation endpoints
        def __init__(self, outer: "ApiClient"):
            self._ = outer

        def recommend(self, req: RecommendationRequest) -> list[RecommendationItem]:
            # Submit recommendation request
            data = self._._post("/recommendations", req.model_dump(exclude_none=True))
            return self._._parse_list(RecommendationItem, data)

        def details(
            self, req: RecommendationRequest, approach_iri: str
        ) -> RecommendationDetailsResponse:
            # Fetch recommendation details
            payload = req.model_dump(exclude_none=True) | {"approach_iri": approach_iri}
            data = self._._post("/recommendations/details", payload)
            return RecommendationDetailsResponse.model_validate(data)

        def ranked_articles(
            self, req: RecommendationRequest, approach_iri: str
        ) -> list[ArticleItem]:
            payload = req.model_dump(exclude_none=True) | {"approach_iri": approach_iri}
            data = self._._post("/recommendations/details/ranked-articles", payload)
            return self._._parse_list(ArticleItem, data)

        def debug_similarity_pre_ranking(self, req: RecommendationRequest) -> dict[str, Any]:
            payload = req.model_dump(exclude_none=True)
            data = self._._post("/recommendations/debug/similarity-pre-ranking", payload)
            if not isinstance(data, dict):
                raise ApiError("Expected a JSON object", body=data)
            return data

    class Users:
        # Wrapper for /users endpoints
        def __init__(self, outer: "ApiClient"):
            self._ = outer

        def login(self, username: str) -> UserSession:
            data = self._._post("/users/login", {"username": username})
            return UserSession.model_validate(data)

        def list_saved_searches(self, user_id: int, limit: int = 20) -> list[SavedSearch]:
            data = self._._get(f"/users/{user_id}/saved-searches?limit={limit}")
            return self._._parse_list(SavedSearch, data)

        def save_search(self, user_id: int, payload: SavedSearchPayload) -> SavedSearch:
            data = self._._post(
                f"/users/{user_id}/saved-searches",
                payload.model_dump(exclude_none=False),
            )
            return SavedSearch.model_validate(data)

    class Events:
        # Wrapper for /events endpoints
        def __init__(self, outer: "ApiClient"):
            self._ = outer

        def create(self, payload: ActivityEventCreate | dict[str, Any]) -> ActivityEvent:
            if isinstance(payload, ActivityEventCreate):
                request_payload = payload.model_dump(exclude_none=True)
            else:
                request_payload = payload
            data = self._._post("/events", request_payload)
            return ActivityEvent.model_validate(data)

    class Feedback:
        # Wrapper for /feedback endpoints
        def __init__(self, outer: "ApiClient"):
            self._ = outer

        def create_method_feedback(
            self,
            payload: MethodFeedbackCreate | dict[str, Any],
        ) -> MethodFeedback:
            if isinstance(payload, MethodFeedbackCreate):
                request_payload = payload.model_dump(exclude_none=True)
            else:
                request_payload = payload
            data = self._._post("/feedback/methods", request_payload)
            return MethodFeedback.model_validate(data)

    @property
    def meta(self) -> "ApiClient.Meta":
        # Access meta API
        return ApiClient.Meta(self)

    @property
    def recommendations(self) -> "ApiClient.Recommendations":
        # Access recommendation API
        return ApiClient.Recommendations(self)

    @property
    def users(self) -> "ApiClient.Users":
        # Access users API
        return ApiClient.Users(self)

    @property
    def events(self) -> "ApiClient.Events":
        # Access events API
        return ApiClient.Events(self)

    @property
    def feedback(self) -> "ApiClient.Feedback":
        # Access feedback API
        return ApiClient.Feedback(self)
