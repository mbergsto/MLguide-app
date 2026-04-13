from __future__ import annotations

from domain.models import MethodFeedback, MethodFeedbackCreate
from integrations.api import ApiClient, ApiConfig


def submit_method_feedback(
    cfg: ApiConfig,
    payload: MethodFeedbackCreate,
) -> MethodFeedback:
    with ApiClient(cfg) as client:
        return client.feedback.create_method_feedback(payload)
