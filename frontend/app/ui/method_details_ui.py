from __future__ import annotations

from collections.abc import Callable
import json
import streamlit as st
import streamlit.components.v1 as components

from models.models import ArticleItem
from utils.utils import build_doi_url


def render_page_title(method_title: str) -> None:
    st.title(method_title)


def render_notebook_preview(rendered_code: str) -> None:
    # st.subheader("Generated ML notebook")
    with st.container(height=420, border=True):
        st.code(rendered_code, language="python")


def render_template_actions(
    template_method: str,
    notebook_json: str,
    has_colab_cfg: bool,
    on_download: Callable[[], None] | None = None,
    on_open_colab: Callable[[], None] | None = None,
) -> bool:
    c1, c2 = st.columns([1.1, 1.0], gap="small", vertical_alignment="center")
    with c1:
        st.download_button(
            label="Download notebook (.ipynb)",
            data=notebook_json,
            file_name=f"{template_method or 'method'}_template.ipynb",
            mime="application/x-ipynb+json",
            width='stretch',
            on_click=on_download,
        )
    with c2:
        return st.button(
            "Open in Google Colab",
            type="primary",
            disabled=not has_colab_cfg,
            width='stretch',
            on_click=on_open_colab,
        )


def render_context_panel(items: list[tuple[str, str]]) -> None:
    with st.container(border=True):
        if not items:
            st.write("-")
            return
        for label, value in items:
            st.markdown(f"**{label}:** {value}")


def render_colab_config_hint() -> None:
    st.caption("Set `GITHUB_TOKEN` and `NOTEBOOKS_REPO_NAME` to enable Colab export.")


def render_colab_error(error: Exception) -> None:
    st.error(f"Could not create Colab link: {error}")


def open_url_in_new_tab(url: str) -> None:
    payload = json.dumps(url)
    components.html(
        f"<script>window.open({payload}, '_blank');</script>",
        height=0,
        width=0,
    )


def render_template_not_found(method_name: str) -> None:
    st.info(f"No template for {method_name}. More methods will be added soon.")


def render_articles_search_controls(
    search_key: str,
    clear_key: str,
    on_clear: Callable[[], None],
) -> str:
    c1, c2 = st.columns([4.0, 1.0], gap="small", vertical_alignment="bottom")
    with c1:
        query = st.text_input(
            "Search articles",
            value="",
            placeholder="Search by title or DOI",
            key=search_key,
            label_visibility="collapsed",
        )
    with c2:
        st.button(
            "Clear",
            key=clear_key,
            width='stretch',
            on_click=on_clear,
        )
    return query.strip()


def render_supporting_articles_header(method_label: str) -> None:
    st.subheader("Relevant articles", 
                 help= f"""A set of possibly relevant articles related to {method_label}. 
                 The articles are ranked based on their relevance to the problem description you provided. 
                 Use the search box to find specific articles by title or DOI.""")


def render_supporting_articles(articles: list[ArticleItem]) -> None:
    with st.container(height=360, border=True):
        if not articles:
            st.write("-")
            return

        for article in articles:
            title = article.label or "Untitled article"
            doi_url = build_doi_url(article.doi)
            st.markdown(f"- **{title}** - [{article.doi}]({doi_url})")


def render_method_feedback_form(
    request_payload: dict,
    approach_iri: str,
) -> dict | None:
    with st.form(f"method_feedback_form_{approach_iri}"):
        st.markdown("**Rate how useful this method was for your problem.**")
        rating = st.radio(
            "Rating",
            options=[1, 2, 3, 4, 5],
            index=2,
            horizontal=True,
            format_func=lambda value: {
                1: "1",
                2: "2",
                3: "3",
                4: "4",
                5: "5",
            }[value],
            key=f"method_feedback_rating_{approach_iri}",
            label_visibility="collapsed",
        )

        feedback_payload = {
            "approach_iri": approach_iri,
            "rating": rating,
            "problem_text": request_payload.get("problem_text"),
            "area_iri": request_payload.get("area_iri"),
            "task_iri": request_payload.get("task_iri"),
            "dataset_type_iri": request_payload.get("dataset_type_iri"),
        }

        submitted = st.form_submit_button("Submit feedback")

    return feedback_payload if submitted else None


def render_error(message: str) -> None:
    st.error(message)
