"""Landing page with hero, features and the How it works flow dialog."""

from __future__ import annotations

import streamlit as st

from . import theme
from .common import go


def _dismiss_flow() -> None:
    st.session_state["show_flow"] = False


@st.dialog("How it works", width="large", on_dismiss=_dismiss_flow)
def how_it_works_dialog() -> None:
    st.markdown(theme.HOW_IT_WORKS_HTML, unsafe_allow_html=True)
    col_a, col_b = st.columns([1.2, 1])
    with col_a:
        if st.button(
            "Get started", key="dialog_get_started", type="primary", width="stretch"
        ):
            st.session_state["show_flow"] = False
            go("settings")
    with col_b:
        if st.button("Close", key="dialog_close", width="stretch"):
            st.session_state["show_flow"] = False
            st.rerun()


def _open_flow() -> None:
    st.session_state["show_flow"] = True
    st.rerun()


def render_landing() -> None:
    st.markdown(theme.HERO_HTML, unsafe_allow_html=True)

    _, col_a, col_b, _ = st.columns(
        [1.45, 1.1, 1.1, 1.45], vertical_alignment="center"
    )
    with col_a:
        if st.button(
            "Get started", key="hero_get_started", type="primary", width="stretch"
        ):
            go("documents")
    with col_b:
        if st.button("How it works", key="hero_how_it_works", width="stretch"):
            _open_flow()

    st.markdown(theme.PROVIDER_STRIP_HTML, unsafe_allow_html=True)
    st.markdown(theme.FEATURES_HTML, unsafe_allow_html=True)
    st.markdown(theme.FLOW_SECTION_HTML, unsafe_allow_html=True)

    _, col_c, col_d, _ = st.columns(
        [1.45, 1.1, 1.1, 1.45], vertical_alignment="center"
    )
    with col_c:
        if st.button(
            "Get started free", key="band_get_started", type="primary", width="stretch"
        ):
            go("settings")
    with col_d:
        if st.button("How it works", key="band_how_it_works", width="stretch"):
            _open_flow()

    st.markdown(theme.FOOTER_HTML, unsafe_allow_html=True)

    if st.session_state.get("show_flow"):
        how_it_works_dialog()
