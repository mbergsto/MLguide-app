from __future__ import annotations

import streamlit as st


def render_sidebar_auth(user: dict | None, error_message: str | None = None) -> tuple[str | None, str | None]:
    with st.sidebar:
        st.markdown("### User" if user else "### Log in")

        if user:
            username = user.get("username", "")
            st.markdown(f"👤 **{username}**")
            if st.button("Log out", key="sidebar_logout", width='stretch'):
                return "logout", None
            return None, None

        if error_message:
            st.error(error_message)

        with st.form("sidebar_login_form", clear_on_submit=False):
            username = st.text_input(
                "Username",
                key="sidebar_login_username",
                placeholder="Enter username",
            )
            submitted = st.form_submit_button("Log in", width='stretch')

        if submitted:
            return "login", username or ""

    return None, None
