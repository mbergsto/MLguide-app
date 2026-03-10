from __future__ import annotations
import streamlit as st


def render_about_content() -> None:
    st.write(
        "MLguide is an ongoing project developed as part of a master’s thesis at NTNU (Norwegian University of Science and Technology),"
        " in the Department of Mechanical and Industrial Engineering."
    )
    st.write(
        "The mission is to provide a tool that helps choose machine learning methods for "
        "product development and production-related problems, and find relevant articles."
    )
    st.markdown(
    """
        [![GitHub](https://img.shields.io/badge/GitHub-black?logo=github)](https://github.com/mbergsto/MLguide)
        [![LinkedIn](https://img.shields.io/badge/LinkedIn-blue?logo=linkedin)](https://www.linkedin.com/in/martin-bergst%C3%B8-5a0ba4251/)
        [![Email](https://img.shields.io/badge/Email-red?logo=gmail)](mailto:mbergst@stud.ntnu.no)
    """
    )
