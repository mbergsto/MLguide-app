# Send method feedback to the backend.

from __future__ import annotations

from domain.models import MethodFeedback, MethodFeedbackCreate
from integrations.api import ApiClient, ApiConfig, ApiError
from services.errors import ServiceError, api_error_message


def submit_method_feedback(
    cfg: ApiConfig,
    payload: MethodFeedbackCreate,
) -> MethodFeedback:
    try:
        with ApiClient(cfg) as client:
            return client.feedback.create_method_feedback(payload)
    except ApiError as exc:
        raise ServiceError(api_error_message(exc, "Could not submit feedback")) from exc
    except Exception as exc:
        raise ServiceError("Could not submit feedback") from exc


def submit_method_feedback_from_form(
    cfg: ApiConfig,
    form_payload: dict,
    session_id: str,
    user_id: int | None,
) -> MethodFeedback:
    payload = MethodFeedbackCreate.model_validate(
        form_payload
        | {
            "session_id": session_id,
            "user_id": user_id,
        }
    )
    return submit_method_feedback(cfg, payload)
