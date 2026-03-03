from __future__ import annotations

import streamlit as st

from domain.models import Option, RecommendationItem
from utils.state_helpers import ensure_multi_select_state, ensure_single_select_state


PARADIGM_GUIDE_SKIP = "Not sure / Skip"
PARADIGM_GUIDE_SUPERVISED = "**Supervised learning**: I have historical data with known outcomes (labels) that I want to predict or classify"
PARADIGM_GUIDE_UNSUPERVISED = "**Unsupervised learning**: The goal is to explore patterns, group similar cases, or detect anomalies without specific known outcomes (labels)"
PARADIGM_GUIDE_REINFORCEMENT = "**Reinforcement learning**: The problem involves learning decisions over time based on feedback or rewards"
PARADIGM_GUIDE_OPTIONS = [
    PARADIGM_GUIDE_SKIP,
    PARADIGM_GUIDE_SUPERVISED,
    PARADIGM_GUIDE_UNSUPERVISED,
    PARADIGM_GUIDE_REINFORCEMENT,
]


def render_page_header() -> None:
    # Main page header
    st.title("MLguide 🤖")
    st.caption("All fields are optional, but each one can help improve the recommendations.")


def _option_maps(options: list[Option]) -> tuple[list[str], dict[str, str]]:
    iris = [o.iri for o in options]
    labels = {o.iri: o.label for o in options}
    return iris, labels


def _contains_any(text: str, candidates: tuple[str, ...]) -> bool:
    text_l = text.lower()
    return any(candidate in text_l for candidate in candidates)


def _suggest_paradigm_iri(paradigms: list[Option], guide_choice: str) -> str | None:
    for option in paradigms:
        label = option.label.lower()
        if guide_choice == PARADIGM_GUIDE_SUPERVISED and _contains_any(
            label, ("supervised",)
        ):
            return option.iri
        if guide_choice == PARADIGM_GUIDE_UNSUPERVISED and _contains_any(
            label, ("unsupervised",)
        ):
            return option.iri
        if guide_choice == PARADIGM_GUIDE_REINFORCEMENT and _contains_any(
            label, ("reinforcement",)
        ):
            return option.iri
    return None


def _render_paradigm_guidance(paradigms: list[Option], paradigm_labels: dict[str, str]) -> None:
    if not paradigms:
        st.session_state["hp_paradigm"] = ""
        return

    guide_choice = st.radio(
        "Which learning paradigm best matches your problem?",
        options=PARADIGM_GUIDE_OPTIONS,
        key="hp_paradigm_guide",
    )
    if guide_choice == PARADIGM_GUIDE_SKIP:
        st.session_state["hp_paradigm"] = ""
        return

    suggested_iri = _suggest_paradigm_iri(paradigms, guide_choice)
    if not suggested_iri:
        st.caption("No direct paradigm match found from labels.")
        st.session_state["hp_paradigm"] = ""
        return

    st.session_state["hp_paradigm"] = suggested_iri


def render_form(
    phases: list[Option],
    clusters: list[Option],
    paradigms: list[Option],
    tasks: list[Option],
    dataset_types: list[Option],
    performance: list[Option],
) -> tuple[dict, bool]:
    cluster_iris, _ = _option_maps(clusters)
    paradigm_iris, paradigm_labels = _option_maps(paradigms)
    task_iris, task_labels = _option_maps(tasks)
    dataset_iris, dataset_labels = _option_maps(dataset_types)
    performance_iris, performance_labels = _option_maps(performance)

    problem_text = st.text_area(
        "Problem description",
        height=110,
        key="hp_problem_text",
        placeholder="Describe your problem",
        label_visibility="collapsed",
    )

    _render_paradigm_guidance(paradigms, paradigm_labels)

    # Lifecycle phase selection is temporarily disabled.
    # Keep state logic commented so it is easy to restore later.
    # ensure_single_select_state("hp_phase", phase_iris, phase_iris[0] if phase_iris else "")
    ensure_single_select_state("hp_paradigm", [""] + paradigm_iris, "")
    ensure_single_select_state("hp_task", [""] + task_iris, "")
    ensure_single_select_state("hp_dataset_type", [""] + dataset_iris, "")
    ensure_multi_select_state("hp_performance", set(performance_iris))

    selected_paradigm_iri = st.session_state.get("hp_paradigm", "")

    # Form groups categorical inputs and only triggers on submit
    with st.form("recommend_form"):
        c2, c3 = st.columns(2)

        # Optional task and dataset context
        with c2:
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

        # Multi-select filters and preferences
        with c3:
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
        # "phase_iri": phase_iri,
        "phase_iri": None,
        "cluster_iris": cluster_iris,
        "paradigm_iri": None if selected_paradigm_iri == "" else selected_paradigm_iri,
        "task_iri": None if task_iri == "" else task_iri,
        "performance_prefs": perf_selected_iris,
        "dataset_type_iri": None if dataset_type_iri == "" else dataset_type_iri,
    }

    return payload, submitted


def _match_symbol(match_count: int | None) -> str:
    return "✓" if (match_count or 0) > 0 else "✗"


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
    col_defs.append(("**Articles**", 1))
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
                st.write(perf_labels or ("No match" if (r.performanceMatches or 0) <= 0 else "Match"))
            col_idx += 1

        if show_task:
            with cols[col_idx]:
                st.write(_match_symbol(r.taskMatch))
            col_idx += 1

        if show_dataset:
            with cols[col_idx]:
                st.write(_match_symbol(r.datasetTypeMatch))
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


def render_error(e: Exception) -> None:
    st.error("Request failed.")
    st.exception(e)
