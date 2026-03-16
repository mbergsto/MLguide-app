from __future__ import annotations

import streamlit as st

from integrations.api import ApiConfig, ApiError
from config.config import settings
from domain.models import RecommendationRequest
from services import analytics_service, recommendations_service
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


def main() -> None:
    st.set_page_config(page_title="MLguide 🤖", layout="wide")

    cfg = ApiConfig()
    analytics_service.track_app_open_once(cfg)
    sidebar_auth_ui.render_sidebar_auth(cfg)
    saved_searches_ui.render_sidebar_saved_searches(cfg)
    ui.render_page_header()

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
    auto_fetch_after_saved_load = bool(
        st.session_state.pop(saved_searches_ui.AUTO_FETCH_AFTER_SAVED_SEARCH_LOAD_KEY, False)
    )

    if submitted or auto_fetch_after_saved_load:
        if submitted:
            analytics_service.track_event(
                cfg,
                event_type="action",
                event_name="get_recommendations",
            )
        try:
            with st.spinner("Fetching recommendations..."):
                rows = recommendations_service.fetch_recommendations(cfg, req)
                debug_data = None
                if settings.show_similarity_debug_tables and (req.problem_text or "").strip():
                    debug_data = recommendations_service.fetch_similarity_pre_ranking_debug(cfg, req)

            st.session_state["last_rows"] = rows
            st.session_state["last_request_payload"] = req.model_dump(exclude_none=True)
            st.session_state["similarity_pre_ranking_debug"] = debug_data
        except ApiError as e:
            ui.render_error(e)
            st.stop()
        except Exception as e:
            ui.render_error(e)
            st.stop()

    rows = st.session_state.get("last_rows", [])
    if not rows:
        return

    debug_data = st.session_state.get("similarity_pre_ranking_debug")
    if settings.show_similarity_debug_tables and isinstance(debug_data, dict):
        ui.render_similarity_pre_ranking_debug(debug_data)

    last_request_payload = st.session_state.get("last_request_payload")
    if isinstance(last_request_payload, dict):
        saved_searches_ui.render_save_search_action(cfg, last_request_payload)

    selected_iri = ui.render_recommendations(rows, last_request_payload)
    if selected_iri:
        st.session_state["selected_approach_iri"] = selected_iri
        st.switch_page("pages/method_details.py", query_params={"approach_iri": selected_iri})
        st.stop()


if __name__ == "__main__":
    main()
