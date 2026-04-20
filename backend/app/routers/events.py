# Routes for recording user activity events.

from __future__ import annotations

import psycopg
from fastapi import APIRouter, HTTPException

from app.schemas.events import ActivityEventCreateRequest, ActivityEventResponse
from app.services import activity_event_service

router = APIRouter()


@router.post("", response_model=ActivityEventResponse)
def create_activity_event(payload: ActivityEventCreateRequest) -> ActivityEventResponse:
    try:
        row = activity_event_service.create_event(payload.model_dump(mode="json"))
    except psycopg.Error as exc:
        raise HTTPException(status_code=500, detail="Database error while creating activity event") from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return ActivityEventResponse.model_validate(row)
