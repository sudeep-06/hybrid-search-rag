"""Shared Streamlit UI helpers: session state, navigation and settings."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

from app.settings import (
    ALL_PROVIDER_IDS,
    DEFAULT_DB_URL,
    EMBED_PROVIDERS,
    LLM_PROVIDERS,
    RERANK_PROVIDERS,
    Settings,
    default_workspace,
    load_default_keys,
    read_secret,
)
from . import theme

ROLE_PRESETS: dict[str, dict[str, dict[str, Any]]] = {
    "llm": LLM_PROVIDERS,
    "embed": EMBED_PROVIDERS,
    "rerank": RERANK_PROVIDERS,
}
ROLE_DEFAULT_PROVIDER = {"llm": "openrouter", "embed": "local", "rerank": "builtin"}
ROLE_NAMES = {"llm": "answer model", "embed": "embedding model", "rerank": "reranker"}

NAV_ITEMS = [
    ("home", "Home"),
    ("documents", "Documents"),
    ("chat", "Chat"),
    ("settings", "Settings"),
]


def esc(value: Any) -> str:
    return html.escape(str(value if value is not None else ""))


def go(page: str) -> None:
    st.session_state["page"] = page
    st.rerun()


def set_flash(message: str, level: str = "success") -> None:
    st.session_state["_flash"] = {"message": message, "level": level}


def show_flash() -> None:
    flash = st.session_state.get("_flash")
    if not flash:
        return
    del st.session_state["_flash"]
    message = str(flash.get("message", ""))
    level = flash.get("level", "success")
    if level == "error":
        st.error(message)
    elif level == "warning":
        st.warning(message)
    elif level == "info":
        st.info(message)
    else:
        st.success(message)


def inject_theme() -> None:
    st.markdown(f"<style>{theme.CSS}</style>", unsafe_allow_html=True)


def _set_default(key: str, value: Any) -> None:
    if key not in st.session_state:
        st.session_state[key] = value


def init_state() -> None:
    defaults = {
        "page": "home",
        "chat_history": [],
        "chat_workspace": None,
        "uploader_nonce": 0,
        "show_flow": False,
        "fetched_models": {},
    }
    for key, value in defaults.items():
        _set_default(key, value)

    for role, provider in ROLE_DEFAULT_PROVIDER.items():
        preset = ROLE_PRESETS[role][provider]
        _set_default(f"{role}_provider", provider)
        _set_default(f"{role}_model", preset.get("default_model", ""))
        _set_default(f"{role}_base_url", preset.get("base_url", ""))

    env_keys = load_default_keys()
    for provider_id in ALL_PROVIDER_IDS:
        _set_default(f"key_{provider_id}", env_keys.get(provider_id, ""))

    _set_default("db_url", read_secret("DATABASE_URL") or DEFAULT_DB_URL)
    _set_default("workspace", default_workspace())
    _set_default("allow_general", True)


def on_provider_change(role: str) -> None:
    """Reset model and base URL when a provider changes."""
    provider = st.session_state.get(f"{role}_provider")
    preset = ROLE_PRESETS.get(role, {}).get(provider)
    if not preset:
        return
    st.session_state[f"{role}_model"] = preset.get("default_model", "")
    st.session_state[f"{role}_base_url"] = preset.get("base_url", "")


def build_settings() -> Settings:
    """Build a Settings object from the current widget state."""
    role_values: dict[str, Any] = {}
    for role in ("llm", "embed", "rerank"):
        provider = str(
            st.session_state.get(f"{role}_provider") or ROLE_DEFAULT_PROVIDER[role]
        )
        if provider not in ROLE_PRESETS[role]:
            provider = ROLE_DEFAULT_PROVIDER[role]
        preset = ROLE_PRESETS[role][provider]
        role_values[f"{role}_provider"] = provider
        role_values[f"{role}_model"] = str(
            st.session_state.get(f"{role}_model") or preset.get("default_model", "")
        )
        role_values[f"{role}_base_url"] = str(
            st.session_state.get(f"{role}_base_url") or ""
        )
        role_values[f"{role}_key"] = str(
            st.session_state.get(f"key_{provider}") or ""
        ).strip()

    workspace = str(st.session_state.get("workspace") or "").strip() or "default"
    return Settings(
        db_url=str(st.session_state.get("db_url") or DEFAULT_DB_URL).strip()
        or DEFAULT_DB_URL,
        workspace=workspace,
        allow_general=bool(st.session_state.get("allow_general", True)),
        **role_values,
    )


def render_nav(active: str) -> None:
    cols = st.columns([3.0, 0.85, 1.35, 0.8, 1.0], vertical_alignment="center")
    with cols[0]:
        st.markdown(theme.BRAND_HTML, unsafe_allow_html=True)
    for col, (page_key, label) in zip(cols[1:], NAV_ITEMS):
        with col:
            is_active = page_key == active
            if st.button(
                label,
                key=f"nav_{page_key}",
                type="primary" if is_active else "secondary",
                width="stretch",
            ):
                if not is_active:
                    go(page_key)


def render_page_head(eyebrow: str, title: str, subtitle: str) -> None:
    st.markdown(
        f'<div class="page-head"><div class="eyebrow">{esc(eyebrow)}</div>'
        f"<h1>{esc(title)}</h1><p>{esc(subtitle)}</p></div>",
        unsafe_allow_html=True,
    )


def render_empty_card(title: str, text: str) -> None:
    st.markdown(
        f'<div class="empty-card"><h3>{esc(title)}</h3><p>{esc(text)}</p></div>',
        unsafe_allow_html=True,
    )
