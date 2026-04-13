from __future__ import annotations

from datetime import datetime
from uuid import UUID

import psycopg
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services import feedback_service

router = APIRouter()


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


@router.post("/methods", response_model=MethodFeedbackResponse)
def create_method_feedback(payload: MethodFeedbackCreateRequest) -> MethodFeedbackResponse:
    try:
        row = feedback_service.create_method_feedback(payload.model_dump(mode="json"))
    except psycopg.Error as exc:
        raise HTTPException(status_code=500, detail="Database error while creating method feedback") from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return MethodFeedbackResponse.model_validate(row)
