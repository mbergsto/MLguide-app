# Request and response models for activity events.

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class ActivityEventCreateRequest(BaseModel):
    session_id: UUID
    event_type: str = Field(min_length=1, max_length=64)
    event_name: str = Field(min_length=1, max_length=128)


class ActivityEventResponse(ActivityEventCreateRequest):
    id: int
    created_at: datetime
