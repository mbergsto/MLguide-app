# Request and response models for method feedback.

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class MethodFeedbackCreateRequest(BaseModel):
    session_id: UUID
    user_id: int | None = None
    approach_iri: str = Field(min_length=1)
    rating: int = Field(ge=1, le=5)
    problem_text: str | None = None
    area_iri: str | None = None
    task_iri: str | None = None
    dataset_type_iri: str | None = None


class MethodFeedbackResponse(MethodFeedbackCreateRequest):
    id: int
    created_at: datetime
