# Routes for storing method feedback.

from __future__ import annotations

import psycopg
from fastapi import APIRouter, HTTPException

from app.schemas.feedback import MethodFeedbackCreateRequest, MethodFeedbackResponse
from app.services import feedback_service

router = APIRouter()


@router.post("/methods", response_model=MethodFeedbackResponse)
def create_method_feedback(payload: MethodFeedbackCreateRequest) -> MethodFeedbackResponse:
    try:
        row = feedback_service.create_method_feedback(payload.model_dump(mode="json"))
    except psycopg.Error as exc:
        raise HTTPException(status_code=500, detail="Database error while creating method feedback") from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return MethodFeedbackResponse.model_validate(row)
