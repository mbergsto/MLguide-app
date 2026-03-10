from __future__ import annotations

import streamlit as st


def render_how_to_content() -> None:
    st.write(
    "All fields are optional, and the filter options are under development.\n"    
    
        "To get recommendations, follow these steps:\n\n"
        "1. Describe your problem in the text box.\n"
        "2. Select any filters you want: ML area, task, dataset type, and performance preferences.\n"
        "3. Click 'Get recommendations'.\n"
        "4. Review the ranked methods in the table.\n"
        "5. Click a method name to open details.\n\n"
        "On the method details page, you can:\n"
        "- View or download a notebook template.\n"
        "- Open the template in Google Colab.\n"
        "- See up to 10 relevant articles.\n\n"
        "Tip: Use the sidebar login to save searches and load them later."
    )
