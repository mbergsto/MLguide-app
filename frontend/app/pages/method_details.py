from __future__ import annotations

import json

from integrations import github_notebook_client
import streamlit as st
import streamlit.components.v1 as components

from integrations.api import ApiConfig, ApiError
from config.config import settings
from domain.models import ArticleItem, MethodFeedbackCreate, RecommendationDetailsResponse, RecommendationRequest
from services import analytics_service, feedback_service, notebook_template_service, recommendations_service
from ui import method_details_ui as ui
from ui import sidebar_auth_ui
from ui import saved_searches_ui
from utils.utils import find_selected_row, get_method_label


st.set_page_config(page_title="MLguide 🤖 - Method details", layout="wide")

cfg = ApiConfig()
analytics_service.track_app_open_once(cfg)
sidebar_auth_ui.render_sidebar_auth(cfg)
saved_searches_ui.render_sidebar_saved_searches(cfg, navigate_home_on_load=True)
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


def _ranked_articles_cache_key(approach_iri: str, request_payload: dict) -> str:
    return f"details_ranked_articles::{approach_iri}::{json.dumps(request_payload, sort_keys=True)}"


def _filter_articles(articles: list[ArticleItem], query: str) -> list[ArticleItem]:
    q = query.strip().lower()
    if not q:
        return articles
    return [
        article
        for article in articles
        if q in (article.label or "").lower() or q in (article.doi or "").lower()
    ]


@st.cache_data(ttl=settings.meta_cache_ttl_seconds, show_spinner=False)
def _load_meta_label_lookup(cfg: ApiConfig) -> dict[str, dict[str, str]]:
    areas, tasks, dataset_types, performance = recommendations_service.fetch_meta_options(cfg)
    return {
        "area": {o.iri: o.label for o in areas},
        "task": {o.iri: o.label for o in tasks},
        "task_family": {o.iri: (o.familyKey or "") for o in tasks},
        "dataset_type": {o.iri: o.label for o in dataset_types},
        "performance": {o.iri: o.label for o in performance},
    }


def _label_or_raw(lookup: dict[str, str], iri: str | None) -> str:
    if not iri:
        return "-"
    return lookup.get(iri, iri)


def _list_labels_or_raw(lookup: dict[str, str], iris: list[str] | None) -> str:
    if not iris:
        return "-"
    return ", ".join(lookup.get(iri, iri) for iri in iris)


def _build_request_context_items(
    request_payload: dict,
    lookup: dict[str, dict[str, str]],
) -> list[tuple[str, str]]:
    return [
        ("ML area", _label_or_raw(lookup.get("area", {}), request_payload.get("area_iri"))),
        ("Task", _label_or_raw(lookup.get("task", {}), request_payload.get("task_iri"))),
        (
            "Dataset type",
            _label_or_raw(lookup.get("dataset_type", {}), request_payload.get("dataset_type_iri")),
        ),
        (
            "Performance prefs",
            _list_labels_or_raw(lookup.get("performance", {}), request_payload.get("performance_prefs")),
        ),
        ("Problem text", request_payload.get("problem_text") or "-"),
    ]


def _build_method_context_items(details: RecommendationDetailsResponse) -> list[tuple[str, str]]:
    description = (details.context.description or "").strip() or "-"
    see_also = (details.context.seeAlso or "").strip()
    see_also_value = f"[{see_also}]({see_also})" if see_also else "-"
    return [
        ("Method Description", description),
        ("See also", see_also_value),
    ]


def _normalize_family_key(value: str | None) -> str | None:
    if not value:
        return None
    normalized = value.strip().lower()
    if normalized.endswith("_family"):
        normalized = normalized.removesuffix("_family")
    return normalized or None


def _api_error_message(error: ApiError) -> str:
    status = f" ({error.status})" if error.status is not None else ""
    return f"{error}{status}"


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
    meta_lookup = _load_meta_label_lookup(cfg)
    request_context_items = _build_request_context_items(payload, meta_lookup)
    selected_task_family = _normalize_family_key(
        meta_lookup.get("task_family", {}).get(payload.get("task_iri") or "")
    )
except Exception:
    # Keep details usable even if metadata lookup fails.
    request_context_items = _build_request_context_items(payload, {})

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
except ApiError as e:
    ui.render_error(_api_error_message(e))
    st.stop()

request_context_items = _build_method_context_items(details) + request_context_items

def _render_articles_panel() -> None:
    ui.render_supporting_articles_header(method_label)
    article_query = ui.render_articles_search_controls(
        search_key=ARTICLE_SEARCH_KEY,
        clear_key=ARTICLE_SEARCH_CLEAR_KEY,
        on_clear=_clear_article_search,
    )
    cache_key = _ranked_articles_cache_key(approach_iri, req.model_dump(exclude_none=True))

    if cache_key not in st.session_state:
        with st.spinner("Loading and ranking relevant articles..."):
            try:
                st.session_state[cache_key] = recommendations_service.fetch_method_ranked_articles(
                    cfg, req, approach_iri
                )
            except ApiError as e:
                ui.render_error(_api_error_message(e))
                st.session_state[cache_key] = []

    ranked_articles = st.session_state.get(cache_key, [])
    filtered_articles = _filter_articles(ranked_articles, article_query)
    ui.render_supporting_articles(filtered_articles)


def _current_user_id() -> int | None:
    user = st.session_state.get(sidebar_auth_ui.AUTH_USER_KEY)
    if not isinstance(user, dict):
        return None
    user_id = user.get("id")
    return user_id if isinstance(user_id, int) else None


def _render_feedback_panel() -> None:
    submitted_feedback = ui.render_method_feedback_form(
        request_payload=payload,
        approach_iri=approach_iri,
    )
    if submitted_feedback is None:
        return

    feedback_payload = MethodFeedbackCreate.model_validate(
        submitted_feedback
        | {
            "session_id": analytics_service.get_or_create_session_id(),
            "user_id": _current_user_id(),
        }
    )

    try:
        feedback_service.submit_method_feedback(cfg, feedback_payload)
        analytics_service.track_event(
            cfg,
            event_type="feedback",
            event_name="method_rating",
        )
        st.session_state[FEEDBACK_SUBMITTED_TOAST_KEY] = True
        st.rerun()
    except ApiError as e:
        ui.render_error(_api_error_message(e))
    except Exception as e:
        st.error(f"Could not submit feedback: {e}")


ui.render_page_title(method_title)

if st.session_state.pop(FEEDBACK_SUBMITTED_TOAST_KEY, False):
    st.toast("Thanks, your rating will help tune future recommendations.")


if rendered_code is None or notebook_json is None:
    ui.render_template_not_found(method_title)
    articles_col, context_col = st.columns(2, gap="large")
    with articles_col:
        _render_articles_panel()
    with context_col:
        _render_feedback_panel()
        ui.render_context_panel(request_context_items)
else:
    left_col, right_col = st.columns([1.65, 1.0], gap="large")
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
                    colab_url = github_notebook_client.upload_notebook_and_get_colab_url(
                        notebook_json=notebook_json,
                        method_key=template_method or "method",
                        token=settings.github_token,
                        repo_name=settings.notebooks_repo_name,
                        branch=settings.notebooks_repo_branch,
                    )
                    st.session_state[colab_key] = colab_url
                    _open_in_new_tab(colab_url)
            except Exception as e:
                ui.render_colab_error(e)

        if not has_colab_cfg:
            ui.render_colab_config_hint()
        _render_articles_panel()
    with right_col:
        _render_feedback_panel()
        ui.render_context_panel(request_context_items)
