from __future__ import annotations

import streamlit as st


def render_how_to_content() -> None:
    st.write(
        "Fill in any fields and click 'Get recommendations' to see ranked ML approaches.\n\n"
        "Recommendations use a collection of ML articles in the project dataset for similarity comparisons and support counts.\n\n"
        "Ranking combines your filters (ML area, task, dataset type, performance) with article support "
        "(how many filtered articles from that collection mention each approach). "
        "If you provide a problem description, a similarity-based ranking is also applied before the standard ranking.\n\n"
        "Click a method to open details, where you can view/download a notebook template and see up to 10 relevant articles for that method.\n\n"
        "Use the sidebar login to save searches and load them later."
    )
