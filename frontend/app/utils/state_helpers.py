from __future__ import annotations

import streamlit as st


AUTH_USER_KEY = "auth_user"
AUTH_ERROR_KEY = "auth_error"
SIDEBAR_SAVED_SEARCHES_ERROR_KEY = "sidebar_saved_searches_error"
SIDEBAR_SAVED_SEARCHES_INFO_KEY = "sidebar_saved_searches_info"
AUTO_FETCH_AFTER_SAVED_SEARCH_LOAD_KEY = "auto_fetch_after_saved_search_load"

FORM_STATE_KEYS = [
    "hp_area",
    "hp_task",
    "hp_dataset_type",
    "hp_performance",
    "hp_problem_text",
]
FORM_MEMORY_KEY = "hp_form_memory"


def ensure_single_select_state(key: str, valid_values: list[str], default_value: str) -> None:
    current = st.session_state.get(key)
    if current not in valid_values:
        st.session_state[key] = default_value


def ensure_multi_select_state(key: str, valid_values: set[str]) -> None:
    current = st.session_state.get(key, [])
    if not isinstance(current, list):
        st.session_state[key] = []
        return
    st.session_state[key] = [v for v in current if v in valid_values]


def restore_form_state() -> None:
    snapshot = st.session_state.get(FORM_MEMORY_KEY)
    if not isinstance(snapshot, dict):
        return

    for key in FORM_STATE_KEYS:
        if key not in st.session_state and key in snapshot:
            value = snapshot[key]
            st.session_state[key] = list(value) if isinstance(value, list) else value


def persist_form_state() -> None:
    snapshot: dict[str, object] = {}
    for key in FORM_STATE_KEYS:
        if key in st.session_state:
            value = st.session_state[key]
            snapshot[key] = list(value) if isinstance(value, list) else value
    st.session_state[FORM_MEMORY_KEY] = snapshot


def reset_home_state() -> None:
    st.session_state.pop("last_rows", None)
    st.session_state.pop("last_request_payload", None)
    st.session_state.pop("selected_approach_iri", None)
    st.session_state.pop(FORM_MEMORY_KEY, None)
    for key in FORM_STATE_KEYS:
        st.session_state.pop(key, None)


def current_user() -> dict | None:
    user = st.session_state.get(AUTH_USER_KEY)
    return user if isinstance(user, dict) else None


def current_user_id() -> int | None:
    user = current_user()
    if user is None:
        return None
    user_id = user.get("id")
    return user_id if isinstance(user_id, int) else None


def set_auth_user(user: dict) -> None:
    st.session_state[AUTH_USER_KEY] = user


def clear_auth_user() -> None:
    st.session_state.pop(AUTH_USER_KEY, None)
    st.session_state.pop(AUTH_ERROR_KEY, None)


def set_auth_error(message: str) -> None:
    st.session_state[AUTH_ERROR_KEY] = message


def pop_auth_error() -> str | None:
    value = st.session_state.pop(AUTH_ERROR_KEY, None)
    return value if isinstance(value, str) else None


def set_saved_searches_info(message: str) -> None:
    st.session_state[SIDEBAR_SAVED_SEARCHES_INFO_KEY] = message


def set_saved_searches_error(message: str) -> None:
    st.session_state[SIDEBAR_SAVED_SEARCHES_ERROR_KEY] = message


def clear_saved_searches_error() -> None:
    st.session_state.pop(SIDEBAR_SAVED_SEARCHES_ERROR_KEY, None)


def pop_saved_searches_info() -> str | None:
    value = st.session_state.pop(SIDEBAR_SAVED_SEARCHES_INFO_KEY, None)
    return value if isinstance(value, str) else None


def pop_saved_searches_error() -> str | None:
    value = st.session_state.pop(SIDEBAR_SAVED_SEARCHES_ERROR_KEY, None)
    return value if isinstance(value, str) else None


def apply_saved_search_to_home_form(search) -> None:
    st.session_state["hp_area"] = search.area_iri or ""
    st.session_state["hp_task"] = search.task_iri or ""
    st.session_state["hp_dataset_type"] = search.dataset_type_iri or ""
    st.session_state["hp_performance"] = list(search.performance_prefs or [])
    st.session_state["hp_problem_text"] = search.problem_text or ""
    st.session_state[AUTO_FETCH_AFTER_SAVED_SEARCH_LOAD_KEY] = True

    st.session_state.pop("last_rows", None)
    st.session_state.pop("last_request_payload", None)
    st.session_state.pop("selected_approach_iri", None)


def pop_auto_fetch_after_saved_search_load() -> bool:
    return bool(st.session_state.pop(AUTO_FETCH_AFTER_SAVED_SEARCH_LOAD_KEY, False))
