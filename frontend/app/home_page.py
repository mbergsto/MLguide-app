from __future__ import annotations

import streamlit as st

from integrations.api import ApiConfig
from config.config import settings
from models.models import RecommendationRequest
from services import analytics_service, auth_service, recommendations_service, saved_searches_service
from services.errors import ServiceError
import utils.state_helpers as state
from ui import home_page_ui as ui
from ui import sidebar_auth_ui
from ui import saved_searches_ui

st.set_page_config(initial_sidebar_state="collapsed")

@st.cache_data(ttl=settings.meta_cache_ttl_seconds, show_spinner="Loading...")
def load_meta_cached(cfg: ApiConfig):
    # Load metadata for form options with caching to avoid redundant API calls.
    return recommendations_service.fetch_meta_options(cfg)


def load_tasks_cached(cfg: ApiConfig, area_iri: str | None):
    # Load tasks dynamically, optionally filtered by selected ML area.
    return recommendations_service.fetch_tasks(cfg, area_iri=area_iri)


def render_sidebar_auth(cfg: ApiConfig) -> None:
    action, username = sidebar_auth_ui.render_sidebar_auth(
        state.current_user(),
        error_message=state.pop_auth_error(),
    )
    if action == "logout":
        state.clear_auth_user()
        st.rerun()
    if action == "login":
        try:
            user = auth_service.login_user(cfg, username or "")
            state.set_auth_user(user.model_dump())
            st.rerun()
        except (ValueError, ServiceError) as exc:
            state.set_auth_error(str(exc))
            st.rerun()


def render_sidebar_saved_searches(cfg: ApiConfig, *, navigate_home_on_load: bool = False) -> None:
    user_id = state.current_user_id()
    if user_id is None:
        return

    info_message = state.pop_saved_searches_info()
    error_message = state.pop_saved_searches_error()
    searches = None
    try:
        searches = saved_searches_service.list_saved_searches(cfg, user_id, limit=10)
    except ServiceError as exc:
        error_message = str(exc)

    selected = saved_searches_ui.render_sidebar_saved_searches(
        searches,
        info_message=info_message,
        error_message=error_message,
    )
    if selected is None:
        return

    state.apply_saved_search_to_home_form(selected)
    if navigate_home_on_load:
        st.switch_page("home_page.py")
        st.stop()
    st.rerun()


def render_save_search_action(cfg: ApiConfig, search_payload: dict) -> None:
    user_id = state.current_user_id()
    if user_id is None:
        return
    if not saved_searches_ui.render_save_search_action(is_logged_in=True):
        return

    try:
        saved = saved_searches_service.save_search(cfg, user_id, search_payload)
        state.set_saved_searches_info(f"Saved search #{saved.id}")
        state.clear_saved_searches_error()
        st.rerun()
    except ServiceError as exc:
        state.set_saved_searches_error(str(exc))
        st.rerun()


def main() -> None:
    st.set_page_config(page_title="MLguide 🤖", layout="wide")

    cfg = ApiConfig()
    analytics_service.track_app_open_once(cfg)
    render_sidebar_auth(cfg)
    render_sidebar_saved_searches(cfg)

    try:
        areas, _tasks, dataset_types, performance = load_meta_cached(cfg)
    except Exception as e:
        ui.render_error(e)
        st.stop()

    state.restore_form_state()
    selected_area_iri = st.session_state.get("hp_area")
    if not isinstance(selected_area_iri, str) or selected_area_iri == "":
        selected_area_iri = None
    tasks = load_tasks_cached(cfg, selected_area_iri)

    _, main_col, _ = st.columns([1, 5, 1])
    with main_col:
        ui.render_page_header()
        payload, submitted = ui.render_form(
            areas=areas,
            tasks=tasks,
            dataset_types=dataset_types,
            performance=performance,
        )
    state.persist_form_state()

    req_payload = dict(payload)
    req_payload.setdefault("max_results", settings.max_results_default)
    req = RecommendationRequest.model_validate(req_payload)
    auto_fetch_after_saved_load = state.pop_auto_fetch_after_saved_search_load()

    if submitted or auto_fetch_after_saved_load:
        if submitted:
            analytics_service.track_event(
                cfg,
                event_type="action",
                event_name="get_recommendations",
            )
        with main_col:
            try:
                with st.spinner("Fetching recommendations..."):
                    rows = recommendations_service.fetch_recommendations(cfg, req)
                    debug_data = None
                    if settings.show_similarity_debug_tables and (req.problem_text or "").strip():
                        debug_data = recommendations_service.fetch_similarity_pre_ranking_debug(cfg, req)

                st.session_state["last_rows"] = rows
                st.session_state["last_request_payload"] = req.model_dump(exclude_none=True)
                st.session_state["similarity_pre_ranking_debug"] = debug_data
            except ServiceError as e:
                ui.render_error(e)
                st.stop()

    rows = st.session_state.get("last_rows", [])
    if not rows:
        return

    _, results_col, _ = st.columns([1, 5, 1])
    with results_col:
        debug_data = st.session_state.get("similarity_pre_ranking_debug")
        if settings.show_similarity_debug_tables and isinstance(debug_data, dict):
            ui.render_similarity_pre_ranking_debug(debug_data)

        last_request_payload = st.session_state.get("last_request_payload")
        if isinstance(last_request_payload, dict):
            render_save_search_action(cfg, last_request_payload)

        selected_iri = ui.render_recommendations(rows, last_request_payload)
    if selected_iri:
        st.session_state["selected_approach_iri"] = selected_iri
        st.switch_page("pages/method_details.py", query_params={"approach_iri": selected_iri})
        st.stop()


if __name__ == "__main__":
    main()
