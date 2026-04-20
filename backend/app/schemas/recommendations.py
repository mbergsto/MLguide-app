# Request models for recommendations and method details.

from __future__ import annotations

from pydantic import BaseModel, Field


class RecommendationRequest(BaseModel):
    problem_text: str | None = None
    area_iri: str | None = None
    max_results: int = Field(default=15, ge=1)
    task_iri: str | None = None
    dataset_type_iri: str | None = None
    performance_prefs: list[str] = Field(default_factory=list)


class RecommendationDetailsRequest(RecommendationRequest):
    approach_iri: str
