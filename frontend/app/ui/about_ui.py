from __future__ import annotations
import streamlit as st


def render_about_content() -> None:
    st.markdown(
    """
        [![GitHub](https://img.shields.io/badge/GitHub-black?logo=github)](https://github.com/mbergsto/MLguide)
        [![LinkedIn](https://img.shields.io/badge/LinkedIn-blue?logo=linkedin)](https://www.linkedin.com/in/martin-bergst%C3%B8-5a0ba4251/)
        [![Email](https://img.shields.io/badge/Email-red?logo=gmail)](mailto:mbergst@stud.ntnu.no)
    """
    )
    
    st.write(
        "MLguide is an ongoing project developed as part of a master’s thesis at NTNU (Norwegian University of Science and Technology),"
        " in the Department of Mechanical and Industrial Engineering."
    )
    st.write(
        "The mission is to provide a tool that helps users choose appropriate machine learning approaches "
        "for product development and production-related problems, supports the implementation of these "
        "solutions, and helps identify relevant research articles."
    )
    st.write(
        "MLguide uses two sources of information: a dataset of relevant machine learning research articles "
        "and a knowledge base describing machine learning methods.\n\n"
        
        "The ranking system is currently under development. At present, the ranking is based on three main steps:\n\n"
        
        "1. **Problem similarity (if a description is provided)** – The system compares your problem description "
        "with research articles in the dataset. Articles are ranked by similarity, and methods used in the most "
        "similar articles are prioritized. If an ML area is selected, the articles are filtered by this first.\n\n"
        
        "2. **Filter matching** – The recommended methods are then evaluated based on how well they match your "
        "selected filters: area, task, dataset type, and performance preferences.\n\n"
        
        "3. **Article support** – Methods are also weighted by how many articles in the dataset use that method "
        "(i.e., the total number of supporting articles).\n\n"
    )

