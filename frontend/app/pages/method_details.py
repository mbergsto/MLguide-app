from __future__ import annotations

import json

import streamlit as st
import streamlit.components.v1 as components

from integrations.api import ApiConfig
from domain.models import RecommendationRequest
from services import (
    analytics_service,
    auth_service,
    colab_service,
    feedback_service,
    method_articles_service,
    method_details_service,
    notebook_template_service,
    recommendations_service,
    saved_searches_service,
)
from services.errors import ServiceError
from ui import method_details_ui as ui
from ui import sidebar_auth_ui
from ui import saved_searches_ui
import utils.state_helpers as state
from utils.utils import find_selected_row, get_method_label


st.set_page_config(page_title="MLguide 🤖 - Method details", layout="wide")

cfg = ApiConfig()
analytics_service.track_app_open_once(cfg)
ARTICLE_SEARCH_KEY = "details_article_search"
ARTICLE_SEARCH_CLEAR_KEY = "details_article_search_clear"
FEEDBACK_SUBMITTED_TOAST_KEY = "method_feedback_submitted_toast"


def _open_in_new_tab(url: str) -> None:
    payload = json.dumps(url)
    components.html(
        f"<script>window.open({payload}, '_blank');</script>",
        height=0,
        width=0,
    )


def _clear_article_search() -> None:
    st.session_state[ARTICLE_SEARCH_KEY] = ""


def _render_sidebar_auth() -> None:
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


def _render_sidebar_saved_searches() -> None:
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
    st.switch_page("home_page.py")
    st.stop()


_render_sidebar_auth()
_render_sidebar_saved_searches()


approach_iri = st.query_params.get("approach_iri")
payload = st.session_state.get("last_request_payload")

if not approach_iri or not payload:
    st.switch_page("home_page.py")
    st.stop()

rows = st.session_state.get("last_rows", [])
selected_row = find_selected_row(rows, approach_iri)
method_label = get_method_label(selected_row)
method_title = method_label or "Selected method"

request_context_items: list[tuple[str, str]] = []
selected_task_family: str | None = None
try:
    request_context_items, selected_task_family = method_details_service.build_request_context(cfg, payload)
except Exception:
    # Keep details usable even if metadata lookup fails.
    request_context_items = method_details_service.build_request_context_items(payload)

notebook = notebook_template_service.prepare_notebook_template(
    approach_iri=approach_iri,
    method_label=method_label,
    method_title=method_title,
    request_payload=payload,
    selected_task_family=selected_task_family,
)
template_method = notebook.template_method
rendered_code = notebook.rendered_code
notebook_json = notebook.notebook_json
has_colab_cfg = notebook.has_colab_cfg
colab_key = f"colab_url_{approach_iri}"

req = RecommendationRequest.model_validate(payload)

try:
    details = recommendations_service.fetch_method_details(cfg, req, approach_iri)
except ServiceError as e:
    ui.render_error(str(e))
    st.stop()

request_context_items = method_details_service.build_method_context_items(details) + request_context_items

def _render_articles_panel() -> None:
    ui.render_supporting_articles_header(method_label)
    article_query = ui.render_articles_search_controls(
        search_key=ARTICLE_SEARCH_KEY,
        clear_key=ARTICLE_SEARCH_CLEAR_KEY,
        on_clear=_clear_article_search,
    )
    cache_key = method_articles_service.ranked_articles_cache_key(
        approach_iri,
        req.model_dump(exclude_none=True),
    )

    if cache_key not in st.session_state:
        with st.spinner("Loading and ranking relevant articles..."):
            try:
                st.session_state[cache_key] = recommendations_service.fetch_method_ranked_articles(
                    cfg, req, approach_iri
                )
            except ServiceError as e:
                ui.render_error(str(e))
                st.session_state[cache_key] = []

    ranked_articles = st.session_state.get(cache_key, [])
    filtered_articles = method_articles_service.filter_articles(ranked_articles, article_query)
    ui.render_supporting_articles(filtered_articles)


def _current_user_id() -> int | None:
    return state.current_user_id()


def _render_feedback_panel() -> None:
    submitted_feedback = ui.render_method_feedback_form(
        request_payload=payload,
        approach_iri=approach_iri,
    )
    if submitted_feedback is None:
        return

    try:
        feedback_service.submit_method_feedback_from_form(
            cfg,
            form_payload=submitted_feedback,
            session_id=analytics_service.get_or_create_session_id(),
            user_id=_current_user_id(),
        )
        analytics_service.track_event(
            cfg,
            event_type="feedback",
            event_name="method_rating",
        )
        st.session_state[FEEDBACK_SUBMITTED_TOAST_KEY] = True
        st.rerun()
    except ServiceError as e:
        ui.render_error(str(e))


ui.render_page_title(method_title)

if st.session_state.pop(FEEDBACK_SUBMITTED_TOAST_KEY, False):
    st.toast("Thanks, your rating will help tune future recommendations.")


if rendered_code is None or notebook_json is None:
    ui.render_template_not_found(method_title)
    articles_col, context_col = st.columns(2, gap="large")
    with context_col:
        _render_feedback_panel()
        ui.render_context_panel(request_context_items)
    with articles_col:
        _render_articles_panel()
else:
    left_col, right_col = st.columns([1.65, 1.0], gap="large")
    with right_col:
        _render_feedback_panel()
        ui.render_context_panel(request_context_items)
    with left_col:
        ui.render_notebook_preview(rendered_code)
        open_colab_clicked = ui.render_template_actions(
            template_method=template_method,
            notebook_json=notebook_json,
            has_colab_cfg=has_colab_cfg,
            on_download=lambda: analytics_service.track_event(
                cfg,
                event_type="action",
                event_name="download",
            ),
            on_open_colab=lambda: analytics_service.track_event(
                cfg,
                event_type="action",
                event_name="open_in_colab",
            ),
        )
        if open_colab_clicked:
            try:
                with st.spinner("Uploading notebook to GitHub..."):
                    colab_url = colab_service.create_colab_url(notebook_json, template_method)
                    st.session_state[colab_key] = colab_url
                    _open_in_new_tab(colab_url)
            except Exception as e:
                ui.render_colab_error(e)

        if not has_colab_cfg:
            ui.render_colab_config_hint()
        _render_articles_panel()
