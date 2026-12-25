"""Hybrid Search RAG — Streamlit entry point.

Run locally:      streamlit run main.py
Streamlit Cloud:  set the main file path to main.py
"""

from __future__ import annotations

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from app.ui.chat_page import render_chat  # noqa: E402
from app.ui.common import (  # noqa: E402
    init_state,
    inject_theme,
    render_nav,
    show_flash,
)
from app.ui.documents_page import render_documents  # noqa: E402
from app.ui.landing import render_landing  # noqa: E402
from app.ui.settings_page import render_settings  # noqa: E402


def main() -> None:
    st.set_page_config(
        page_title="Hybrid RAG · Document Q&A",
        page_icon="🔎",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    inject_theme()
    init_state()

    page = str(st.session_state.get("page") or "home")
    if page not in ("home", "documents", "chat", "settings"):
        page = "home"

    render_nav(page)
    show_flash()

    if page == "documents":
        render_documents()
    elif page == "chat":
        render_chat()
    elif page == "settings":
        render_settings()
    else:
        render_landing()


if __name__ == "__main__":
    main()
