# Send app activity events to the backend.

from __future__ import annotations

import logging
from uuid import uuid4

import streamlit as st

from integrations.api import ApiClient, ApiConfig, ApiError

logger = logging.getLogger(__name__)

SESSION_ID_KEY = "anonymous_session_id"
APP_OPEN_TRACKED_KEY = "activity_app_open_tracked"


def get_or_create_session_id() -> str:
    session_id = st.session_state.get(SESSION_ID_KEY)
    if isinstance(session_id, str) and session_id:
        return session_id

    session_id = str(uuid4())
    st.session_state[SESSION_ID_KEY] = session_id
    return session_id


def track_event(cfg: ApiConfig, event_type: str, event_name: str) -> None:
    payload = {
        "session_id": get_or_create_session_id(),
        "event_type": event_type,
        "event_name": event_name,
    }
    try:
        with ApiClient(cfg) as client:
            client.events.create(payload)
    except ApiError as exc:
        logger.warning("Failed to track activity event %s/%s: %s", event_type, event_name, exc)
    except Exception as exc:
        logger.warning("Unexpected error while tracking activity event %s/%s: %s", event_type, event_name, exc)


def track_app_open_once(cfg: ApiConfig) -> None:
    if st.session_state.get(APP_OPEN_TRACKED_KEY):
        return

    track_event(cfg, event_type="page_view", event_name="app_open")
    st.session_state[APP_OPEN_TRACKED_KEY] = True
