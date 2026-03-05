from __future__ import annotations

import streamlit as st


def render_how_to_content() -> None:
    st.write(
        "Fill in any of the fields to get recommendations. The more fields you fill in, the better the recommendations will be.\n\n"
        "When you click the 'Get recommendations' button, a ranked list of machine learning approaches appears below. "
        "At the moment, relevance is based on how many articles in the dataset use each approach filtered by ML area, while task, dataset type, and performance preferences also affect the ranking.\n\n"
        "If you click a listed ML approach, you are taken to a details page. There you can view a notebook code template for that method, download it or open it in Google Colab, and see a list of dataset articles that use the approach. "
        "These articles are ranked by similarity to your problem description.\n\n"
        "Right now, the problem description is only used to find similar problems in the project's article dataset, not in the ranking of ML approaches.\n\n"
        "There is also a simple login in the sidebar where users can save searches and view their saved searches."
    )
