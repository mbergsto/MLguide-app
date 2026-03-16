from __future__ import annotations

from datetime import datetime
from uuid import UUID

import psycopg
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services import activity_event_service

router = APIRouter()


class ActivityEventCreateRequest(BaseModel):
    session_id: UUID
    event_type: str = Field(min_length=1, max_length=64)
    event_name: str = Field(min_length=1, max_length=128)


class ActivityEventResponse(ActivityEventCreateRequest):
    id: int
    created_at: datetime


@router.post("", response_model=ActivityEventResponse)
def create_activity_event(payload: ActivityEventCreateRequest) -> ActivityEventResponse:
    try:
        row = activity_event_service.create_event(payload.model_dump(mode="json"))
    except psycopg.Error as exc:
        raise HTTPException(status_code=500, detail="Database error while creating activity event") from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return ActivityEventResponse.model_validate(row)
