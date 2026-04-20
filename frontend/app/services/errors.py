# Shared errors used by service modules.

from __future__ import annotations

from integrations.api import ApiError


class ServiceError(Exception):
    pass


def api_error_message(error: ApiError, fallback: str) -> str:
    detail = error.body.get("detail") if isinstance(error.body, dict) else str(error.body or "")
    return detail or fallback
