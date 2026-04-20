# Load and save user searches.

from __future__ import annotations

from models.models import SavedSearch, SavedSearchPayload
from integrations.api import ApiClient, ApiConfig, ApiError
from services.errors import ServiceError, api_error_message


def list_saved_searches(
    cfg: ApiConfig,
    user_id: int,
    limit: int = 10,
) -> list[SavedSearch]:
    try:
        with ApiClient(cfg) as client:
            return client.users.list_saved_searches(user_id=user_id, limit=limit)
    except ApiError as exc:
        raise ServiceError(api_error_message(exc, "Unable to load saved searches")) from exc
    except Exception as exc:
        raise ServiceError("Unable to load saved searches") from exc


def save_search(
    cfg: ApiConfig,
    user_id: int,
    search_payload: dict,
) -> SavedSearch:
    try:
        payload = SavedSearchPayload.model_validate(search_payload)
        with ApiClient(cfg) as client:
            return client.users.save_search(user_id=user_id, payload=payload)
    except ApiError as exc:
        raise ServiceError(api_error_message(exc, "Failed to save search")) from exc
    except Exception as exc:
        raise ServiceError("Failed to save search") from exc
