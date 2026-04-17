from __future__ import annotations

from datetime import datetime

import streamlit as st

from domain.models import SavedSearch


SIDEBAR_SAVED_SEARCHES_LOAD_SELECT_KEY = "sidebar_saved_searches_load_select"


def _format_saved_time(raw: str) -> str:
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return dt.strftime("%Y-%m-%d")
    except Exception:
        return raw


def _saved_search_label(search: SavedSearch) -> str:
    text = (search.problem_text or "").strip()
    return (text[:28] + "...") if len(text) > 28 else (text or "no-description")


def render_save_search_action(is_logged_in: bool) -> bool:
    if not is_logged_in:
        return False
    st.caption("Logged in users can save this search for later.")
    return st.button("Save this search", key="save_current_search_button")


def render_sidebar_saved_searches(
    searches: list[SavedSearch] | None,
    *,
    info_message: str | None = None,
    error_message: str | None = None,
) -> SavedSearch | None:
    with st.sidebar:
        st.markdown("### Saved searches")

        if info_message:
            st.success(info_message)
        if error_message:
            st.error(error_message)
        if searches is None:
            return None
        if not searches:
            st.caption("No saved searches yet.")
            return None

        st.table(
            [
                {
                    "Saved": _format_saved_time(search.created_at),
                    "Problem": ((search.problem_text or "").strip()[:32] or "-"),
                }
                for search in searches
            ]
        )

        by_id = {search.id: search for search in searches}
        selected_id = st.selectbox(
            "Select saved search",
            options=list(by_id.keys()),
            format_func=lambda search_id: _saved_search_label(by_id[search_id]),
            key=SIDEBAR_SAVED_SEARCHES_LOAD_SELECT_KEY,
            label_visibility="collapsed",
        )

        if st.button("Load selected", key="sidebar_load_saved_search", width='stretch'):
            return by_id[selected_id]

    return None
