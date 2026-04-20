# Request and response models for users and saved searches.

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(min_length=4, max_length=64)


class UserResponse(BaseModel):
    id: int
    username: str
    created_at: datetime


class SavedSearchPayload(BaseModel):
    problem_text: str | None = None
    area_iri: str | None = None
    max_results: int | None = None
    task_iri: str | None = None
    conditions: list[str] | None = None
    performance_prefs: list[str] | None = None
    dataset_type_iri: str | None = None


class SavedSearchResponse(SavedSearchPayload):
    id: int
    user_id: int
    created_at: datetime
