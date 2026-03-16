from __future__ import annotations

import streamlit as st

from config.config import settings
from domain.models import Option, RecommendationItem
from ui import about_ui
from ui import how_to_ui
from utils.state_helpers import ensure_multi_select_state, ensure_single_select_state


def _normalize_label(label: str) -> str:
    return " ".join(label.strip().lower().replace("_", " ").replace("-", " ").split())


PERFORMANCE_LABEL_ALLOWLIST = {
    "accurate",
    "explainable",
    "fast training",
    # Temporarily excluded:
    # "large memory footprint",
    # "long training time",
    # "scalable",
}


@st.dialog("About")
def _open_about_dialog() -> None:
    about_ui.render_about_content()


@st.dialog("How to")
def _open_how_to_dialog() -> None:
    how_to_ui.render_how_to_content()


def render_page_header() -> None:
    title_col, how_to_col, about_col, feedback_col = st.columns([10, 1, 1, 2])
    with title_col:
        st.title("MLguide 🤖")
        st.caption("All fields are optional, but each one can help improve the recommendations.")
    with how_to_col:
        if st.button("How to", width='stretch'):
            _open_how_to_dialog()
    with about_col:
        if st.button("About", width='stretch'):
            _open_about_dialog()
    with feedback_col:
        if settings.feedback_form_url:
            st.link_button("Give feedback", settings.feedback_form_url, width="stretch")
        else:
            st.button("Give feedback", disabled=True, width="stretch")

def _option_maps(options: list[Option]) -> tuple[list[str], dict[str, str]]:
    iris = [o.iri for o in options]
    labels = {o.iri: o.label for o in options}
    return iris, labels


def render_form(
    areas: list[Option],
    tasks: list[Option],
    dataset_types: list[Option],
    performance: list[Option],
) -> tuple[dict, bool]:
    area_iris, area_labels = _option_maps(areas)
    task_iris, task_labels = _option_maps(tasks)
    dataset_iris, dataset_labels = _option_maps(dataset_types)
    filtered_performance = [
        option
        for option in performance
        if _normalize_label(option.label) in PERFORMANCE_LABEL_ALLOWLIST
    ]
    performance_iris, performance_labels = _option_maps(filtered_performance)

    problem_text = st.text_area(
        "Problem description",
        height=110,
        key="hp_problem_text",
        placeholder="Describe your problem",
        label_visibility="collapsed",
    )

    ensure_single_select_state("hp_area", [""] + area_iris, "")
    ensure_single_select_state("hp_task", [""] + task_iris, "")
    ensure_single_select_state("hp_dataset_type", [""] + dataset_iris, "")
    ensure_multi_select_state("hp_performance", set(performance_iris))

    # Keep ML area outside the form so task options can refresh immediately on change.
    area_iri = st.selectbox(
        "ML area",
        options=[""] + area_iris,
        format_func=lambda iri: "—" if iri == "" else area_labels[iri],
        key="hp_area",
    )

    # Form groups categorical inputs and only triggers on submit
    with st.form("recommend_form"):
        task_iri = st.selectbox(
            "Task",
            options=[""] + task_iris,
            format_func=lambda iri: "—" if iri == "" else task_labels[iri],
            key="hp_task",
        )
        dataset_type_iri = st.selectbox(
            "Dataset type",
            options=[""] + dataset_iris,
            format_func=lambda iri: "—" if iri == "" else dataset_labels[iri],
            key="hp_dataset_type",
        )
        perf_selected_iris = st.multiselect(
            "Performance preferences",
            options=performance_iris,
            format_func=lambda iri: performance_labels[iri],
            key="hp_performance",
        )

        # Submit button returns True only in the submit rerun
        submitted = st.form_submit_button("Get recommendations")

    # Normalize form values into API payload
    payload = {
        "problem_text": problem_text.strip() or None,
        "area_iri": None if area_iri == "" else area_iri,
        "task_iri": None if task_iri == "" else task_iri,
        "performance_prefs": perf_selected_iris,
        "dataset_type_iri": None if dataset_type_iri == "" else dataset_type_iri,
    }

    return payload, submitted


def _match_symbol(match_count: int | None) -> str:
    return ":green[✓]" if (match_count or 0) > 0 else "✗"


def _format_label_list(value: str | None) -> str:
    if not value:
        return ""
    labels = [part.strip() for part in value.split("||") if part.strip()]
    deduped = list(dict.fromkeys(labels))
    return ", ".join(deduped)


def render_recommendations(
    rows: list[RecommendationItem], request_payload: dict | None = None
) -> str | None:
    # Section header
    st.subheader("Possible ML Methods")
    st.caption("Click on a method to see more details.")

    # Empty state
    if not rows:
        st.info("No methods found for the selected inputs.")
        return None
    
    show_performance = bool(request_payload and request_payload.get("performance_prefs"))
    show_task = bool(request_payload and request_payload.get("task_iri"))
    show_dataset = bool(request_payload and request_payload.get("dataset_type_iri"))

    col_defs: list[tuple[str, int]] = [("", 4)]
    if show_performance:
        col_defs.append(("**Performance**", 3))
    if show_task:
        col_defs.append(("**Task**", 1))
    if show_dataset:
        col_defs.append(("**Dataset**", 1))
    col_defs.append(("**Article count**", 1))
    col_defs.append(("**Note**", 4))

    hcols = st.columns([width for _, width in col_defs])
    for idx, (label, _) in enumerate(col_defs):
        hcols[idx].markdown(label)

    # Render each recommendation as a row with an action button
    for r in rows:
        method_label = r.methodLabel or r.method or "Unnamed method"
        cols = st.columns([width for _, width in col_defs])
        col_idx = 0

        with cols[col_idx]:
            # Button returns True in the rerun where it is clicked
            clicked = st.button(method_label, key=f"method_{r.approach}")
        col_idx += 1

        if show_performance:
            with cols[col_idx]:
                perf_labels = _format_label_list(r.performanceLabels)
                st.write(perf_labels or ("-" if (r.performanceMatches or 0) <= 0 else "Match"))
            col_idx += 1

        if show_task:
            with cols[col_idx]:
                st.markdown(_match_symbol(r.taskMatch))
            col_idx += 1

        if show_dataset:
            with cols[col_idx]:
                st.markdown(_match_symbol(r.datasetTypeMatch))
            col_idx += 1

        with cols[col_idx]:
            st.write(f"{r.supportingArticles or 0}")
        col_idx += 1

        with cols[col_idx]:
            note_labels = _format_label_list(r.noteLabels)
            st.write(note_labels or "-")

        # Return the selected approach identifier
        if clicked:
            return r.approach

    return None


def render_similarity_pre_ranking_debug(debug_data: dict) -> None:
    top_articles = debug_data.get("topArticles") or []
    cross_encoder_top_articles = debug_data.get("crossEncoderTopArticles") or []
    method_mentions = debug_data.get("methodMentions") or []
    approach_mention_counts = debug_data.get("approachMentionCounts") or []

    with st.expander("Temporary debug: similarity pre-ranking", expanded=False):
        st.caption(
            "Shows the top 50 similar articles (after optional ML-area filtering) and method mentions used for pre-ranking."
        )

        st.markdown("Method mentions in selected articles")
        if method_mentions:
            doi_rank = {
                str(row.get("doi") or ""): idx
                for idx, row in enumerate(top_articles)
                if row.get("doi")
            }
            cross_encoder_rank = {
                str(row.get("doi") or ""): idx
                for idx, row in enumerate(cross_encoder_top_articles)
                if row.get("doi")
            }
            mention_rows = [
                {
                    "Article": row.get("articleLabel") or "",
                    "DOI": row.get("doi") or "",
                    "Method": row.get("methodLabel") or "",
                    "Approach": row.get("approachLabel") or "",
                    "Embed Rank": doi_rank.get(str(row.get("doi") or ""), len(doi_rank) + 1) + 1,
                    "Cross Rank": cross_encoder_rank.get(
                        str(row.get("doi") or ""),
                        len(cross_encoder_rank) + 1,
                    )
                    + 1,
                    "Rank Delta (Cross-Embed)": (
                        cross_encoder_rank.get(
                            str(row.get("doi") or ""),
                            len(cross_encoder_rank) + 1,
                        )
                        - doi_rank.get(str(row.get("doi") or ""), len(doi_rank) + 1)
                    ),
                    "_rank": doi_rank.get(str(row.get("doi") or ""), len(doi_rank) + 1),
                }
                for row in method_mentions
            ]
            mention_rows.sort(key=lambda row: (int(row.get("_rank", 0)), str(row.get("Method") or "")))
            for row in mention_rows:
                row.pop("_rank", None)
            st.dataframe(mention_rows, width='stretch', hide_index=True)
        else:
            st.write("No method mentions found.")

        st.markdown("Method mentions after cross-encoder reranking")
        if method_mentions:
            reranked_rows = [
                {
                    "Article": row.get("articleLabel") or "",
                    "DOI": row.get("doi") or "",
                    "Method": row.get("methodLabel") or "",
                    "Approach": row.get("approachLabel") or "",
                    "Embed Rank": doi_rank.get(str(row.get("doi") or ""), len(doi_rank) + 1) + 1,
                    "Cross Rank": cross_encoder_rank.get(
                        str(row.get("doi") or ""),
                        len(cross_encoder_rank) + 1,
                    )
                    + 1,
                    "Rank Delta (Cross-Embed)": (
                        cross_encoder_rank.get(
                            str(row.get("doi") or ""),
                            len(cross_encoder_rank) + 1,
                        )
                        - doi_rank.get(str(row.get("doi") or ""), len(doi_rank) + 1)
                    ),
                    "_rank": cross_encoder_rank.get(
                        str(row.get("doi") or ""),
                        len(cross_encoder_rank) + 1,
                    ),
                }
                for row in method_mentions
            ]
            reranked_rows.sort(key=lambda row: (int(row.get("_rank", 0)), str(row.get("Method") or "")))
            for row in reranked_rows:
                row.pop("_rank", None)
            st.dataframe(reranked_rows, width='stretch', hide_index=True)
        else:
            st.write("No method mentions found.")

        st.markdown("Approach mention frequency")
        if approach_mention_counts:
            freq_rows = [
                {
                    "Approach": row.get("approachLabel") or "",
                    "Mentions": row.get("mentions") or 0,
                    "Weighted Score": round(float(row.get("weightedScore") or 0.0), 4),
                }
                for row in approach_mention_counts
            ]
            st.dataframe(freq_rows, width='stretch', hide_index=True)
        else:
            st.write("No approach mention counts found.")


def render_error(e: Exception) -> None:
    st.error("Request failed.")
    st.exception(e)
