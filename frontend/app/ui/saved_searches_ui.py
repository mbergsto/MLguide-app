from __future__ import annotations

from datetime import datetime

import streamlit as st

from domain.models import SavedSearch
from services import saved_searches_service
from services.errors import ServiceError
from ui.sidebar_auth_ui import AUTH_USER_KEY


SIDEBAR_SAVED_SEARCHES_ERROR_KEY = "sidebar_saved_searches_error"
SIDEBAR_SAVED_SEARCHES_INFO_KEY = "sidebar_saved_searches_info"
SIDEBAR_SAVED_SEARCHES_LOAD_SELECT_KEY = "sidebar_saved_searches_load_select"
AUTO_FETCH_AFTER_SAVED_SEARCH_LOAD_KEY = "auto_fetch_after_saved_search_load"


def _current_user_id() -> int | None:
    user = st.session_state.get(AUTH_USER_KEY)
    if not isinstance(user, dict):
        return None
    user_id = user.get("id")
    return user_id if isinstance(user_id, int) else None


def _format_saved_time(raw: str) -> str:
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return dt.strftime("%Y-%m-%d")
    except Exception:
        return raw


def _saved_search_label(search: SavedSearch) -> str:
    text = (search.problem_text or "").strip()
    snippet = (text[:28] + "...") if len(text) > 28 else (text or "no-description")
    return snippet


def _apply_saved_search_to_home_form(search: SavedSearch) -> None:
    st.session_state["hp_area"] = search.area_iri or ""
    st.session_state["hp_task"] = search.task_iri or ""
    st.session_state["hp_dataset_type"] = search.dataset_type_iri or ""
    st.session_state["hp_performance"] = list(search.performance_prefs or [])
    st.session_state["hp_problem_text"] = search.problem_text or ""
    st.session_state[AUTO_FETCH_AFTER_SAVED_SEARCH_LOAD_KEY] = True

    st.session_state.pop("last_rows", None)
    st.session_state.pop("last_request_payload", None)
    st.session_state.pop("selected_approach_iri", None)


def render_save_search_action(cfg, search_payload: dict) -> None:
    user_id = _current_user_id()
    if user_id is None:
        return

    st.caption("Logged in users can save this search for later.")
    if not st.button("Save this search", key="save_current_search_button"):
        return

    try:
        saved = saved_searches_service.save_search(cfg, user_id, search_payload)
        st.session_state[SIDEBAR_SAVED_SEARCHES_INFO_KEY] = f"Saved search #{saved.id}"
        st.session_state.pop(SIDEBAR_SAVED_SEARCHES_ERROR_KEY, None)
        st.rerun()
    except ServiceError as exc:
        st.session_state[SIDEBAR_SAVED_SEARCHES_ERROR_KEY] = str(exc)
        st.rerun()


def render_sidebar_saved_searches(cfg, *, navigate_home_on_load: bool = False) -> None:
    user_id = _current_user_id()
    if user_id is None:
        return

    with st.sidebar:
        st.markdown("### Saved searches")

        info_message = st.session_state.pop(SIDEBAR_SAVED_SEARCHES_INFO_KEY, None)
        if info_message:
            st.success(info_message)

        error_message = st.session_state.pop(SIDEBAR_SAVED_SEARCHES_ERROR_KEY, None)
        if error_message:
            st.error(error_message)

        try:
            searches = saved_searches_service.list_saved_searches(cfg, user_id, limit=10)
        except ServiceError as exc:
            st.caption(str(exc))
            return

        if not searches:
            st.caption("No saved searches yet.")
            return

        st.table(
            [
                {
                    "Saved": _format_saved_time(s.created_at),
                    "Problem": ((s.problem_text or "").strip()[:32] or "-"),
                }
                for s in searches
            ]
        )

        by_id = {s.id: s for s in searches}
        selected_id = st.selectbox(
            "Select saved search",
            options=list(by_id.keys()),
            format_func=lambda search_id: _saved_search_label(by_id[search_id]),
            key=SIDEBAR_SAVED_SEARCHES_LOAD_SELECT_KEY,
            label_visibility="collapsed",
        )

        if st.button("Load selected", key="sidebar_load_saved_search", width='stretch'):
            selected = by_id[selected_id]
            _apply_saved_search_to_home_form(selected)
            if navigate_home_on_load:
                st.switch_page("home_page.py")
                st.stop()
            st.rerun()
