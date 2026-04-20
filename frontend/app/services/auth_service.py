# Handle user login.

from __future__ import annotations

from domain.models import UserSession
from integrations.api import ApiClient, ApiConfig, ApiError
from services.errors import ServiceError, api_error_message


def login_user(cfg: ApiConfig, username: str) -> UserSession:
    clean_username = username.strip()
    if not clean_username:
        raise ValueError("Please enter a username.")
    if len(clean_username) < 4:
        raise ValueError("Username must be at least 4 characters.")

    try:
        with ApiClient(cfg) as client:
            return client.users.login(clean_username)
    except ApiError as exc:
        raise ServiceError(api_error_message(exc, "Login failed")) from exc
    except Exception as exc:
        raise ServiceError("Login failed") from exc
