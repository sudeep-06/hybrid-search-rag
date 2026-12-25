"""Settings page: provider selection, API keys, models, reranker, storage."""

from __future__ import annotations

import streamlit as st

from app import providers, store
from app.settings import Settings
from .common import (
    ROLE_DEFAULT_PROVIDER,
    ROLE_PRESETS,
    build_settings,
    on_provider_change,
    render_page_head,
    set_flash,
)

ROLE_DESCRIPTIONS = {
    "llm": "The model that writes your answers. Use any OpenAI-compatible provider, Anthropic Claude, or a local Ollama model.",
    "embed": "Turns document passages and questions into vectors for semantic search. Use a hosted provider or the offline built-in embedder.",
    "rerank": "Scores the shortlisted passages against your question. An API reranker improves precision; the built-in reranker works with no key.",
}

ROLE_PLACEHOLDERS = {
    "llm": "e.g. openai/gpt-6.2-sol, claude-sonnet-5-6, gemini-3.8-flash",
    "embed": "e.g. text-embedding-3-small, gemini-embedding-001",
    "rerank": "e.g. cohere/rerank-5-fast, rerank-v5.0-pro",
}


def _model_options(role: str, provider: str) -> list[str]:
    preset = ROLE_PRESETS[role][provider]
    cached = st.session_state.get("fetched_models", {}).get(f"{role}:{provider}", [])
    current = str(
        st.session_state.get(f"{role}_model") or preset.get("default_model") or ""
    )
    options: list[str] = []
    for item in [current, *preset.get("models", []), *cached]:
        item = str(item)
        if item and item not in options:
            options.append(item)
    return options


def _needs_model(role: str, provider: str) -> bool:
    preset = ROLE_PRESETS[role][provider]
    if preset.get("compat") == "local":
        return False
    if role == "rerank" and provider in ("builtin", "none"):
        return False
    return True


def _needs_base_url(role: str, provider: str) -> bool:
    return provider in ("custom", "ollama")


def _active_key_providers() -> list[str]:
    active: list[str] = []
    for role in ("llm", "embed", "rerank"):
        provider = str(
            st.session_state.get(f"{role}_provider") or ROLE_DEFAULT_PROVIDER[role]
        )
        preset = ROLE_PRESETS.get(role, {}).get(provider, {})
        if preset.get("requires_key") and provider not in active:
            active.append(provider)
    return active


def _render_keys_section() -> None:
    active = _active_key_providers()
    with st.container(border=True):
        st.markdown("#### API keys")
        if not active:
            st.caption(
                "No API keys are needed for the current setup. Local embedder, built-in reranker and Ollama need no key."
            )
            return
        st.caption(
            "Keys stay in this browser session only. On Streamlit Cloud, add them in App settings → Secrets so they load automatically."
        )
        providers_list = list(active)
        cols = st.columns(min(2, len(providers_list))) if len(providers_list) > 1 else [st.container()]
        for index, provider in enumerate(providers_list):
            preset = next(
                (
                    ROLE_PRESETS[role][provider]
                    for role in ("llm", "embed", "rerank")
                    if provider in ROLE_PRESETS[role]
                ),
                {},
            )
            label = str(preset.get("label", provider))
            col = cols[index % len(cols)]
            with col:
                st.text_input(
                    f"{label} API key",
                    key=f"key_{provider}",
                    type="password",
                    placeholder="Paste your key",
                    help=f"Used for the {label} provider in your current setup.",
                )


def _test_llm(settings: Settings) -> str:
    text = providers.complete_chat(
        settings,
        [{"role": "user", "content": "Reply with the single word: OK."}],
        system="You are a connection test. Reply with OK.",
        max_tokens=64,
    )
    return (text.strip() or "OK")[:80]


def _test_embedding(settings: Settings) -> int:
    vectors = providers.embed_texts(settings, ["connection test"])
    if not vectors or not vectors[0]:
        raise providers.ProviderError("The provider returned an empty embedding.")
    return len(vectors[0])


def _test_rerank(settings: Settings) -> tuple[bool, str]:
    candidates = [
        {"text": "Hybrid search combines keyword and semantic retrieval.", "fused_score": 0.5},
        {"text": "Bananas are yellow fruits.", "fused_score": 0.4},
    ]
    results, warning, used_api = providers.rerank_chunks(
        settings, "How does hybrid search work?", candidates, top_n=2
    )
    if warning:
        return False, warning
    if not results:
        return False, "The reranker returned no results."
    return used_api, "Reranker responded with a ranked list."


def _render_provider_and_model(role: str, settings: Settings) -> None:
    provider_ids = list(ROLE_PRESETS[role].keys())
    provider = str(
        st.session_state.get(f"{role}_provider") or ROLE_DEFAULT_PROVIDER[role]
    )
    if provider not in provider_ids:
        provider = ROLE_DEFAULT_PROVIDER[role]
    preset = ROLE_PRESETS[role][provider]

    st.caption(ROLE_DESCRIPTIONS[role])

    col_provider, col_model = st.columns([1, 1.35], vertical_alignment="top")
    with col_provider:
        st.selectbox(
            "Provider",
            options=provider_ids,
            index=provider_ids.index(provider),
            format_func=lambda pid: str(ROLE_PRESETS[role][pid].get("label", pid)),
            key=f"{role}_provider",
            on_change=on_provider_change,
            args=(role,),
            help="Pick any provider. You can change it at any time.",
        )
    with col_model:
        if _needs_model(role, provider):
            options = _model_options(role, provider)
            current = str(st.session_state.get(f"{role}_model") or (options[0] if options else ""))
            if options and provider != "custom":
                st.selectbox(
                    "Model",
                    options=options,
                    index=options.index(current) if current in options else 0,
                    key=f"{role}_model",
                    accept_new_options=True,
                    placeholder=ROLE_PLACEHOLDERS[role],
                    help="Pick a common model or type any model ID, then press Enter.",
                )
            else:
                st.text_input(
                    "Model",
                    key=f"{role}_model",
                    placeholder=ROLE_PLACEHOLDERS[role],
                    help="Enter the exact model ID expected by this provider.",
                )
        elif role == "embed":
            st.caption(
                "Built-in offline embedder: no model choice and no API key needed."
            )
        else:
            st.caption("This reranker mode uses no external model.")

    if _needs_base_url(role, provider):
        st.text_input(
            "Base URL",
            key=f"{role}_base_url",
            placeholder="https://your-endpoint/v1",
            help="OpenAI-compatible base URL. For Ollama the default is http://localhost:11434/v1.",
        )

    preset_label = str(preset.get("label", provider))
    is_fixed = not _needs_model(role, provider)
    if not is_fixed:
        col_test, col_fetch, _ = st.columns([1.1, 1.4, 1.6], vertical_alignment="center")
        with col_test:
            if st.button("Test connection", key=f"{role}_test", width="stretch"):
                draft = build_settings()
                with st.spinner(f"Testing {preset_label}…"):
                    try:
                        if role == "llm":
                            reply = _test_llm(draft)
                            st.success(f"Connected. Model replied: {reply}")
                        elif role == "embed":
                            dims = _test_embedding(draft)
                            st.success(f"Connected. Embeddings have {dims} dimensions.")
                        else:
                            used_api, message = _test_rerank(draft)
                            if used_api:
                                st.success(message)
                            else:
                                st.warning(message)
                    except Exception as exc:  # noqa: BLE001
                        st.error(str(exc))
        with col_fetch:
            if st.button("Load models", key=f"{role}_fetch", width="stretch"):
                draft = build_settings()
                try:
                    models = providers.fetch_models(draft, role)
                except Exception as exc:  # noqa: BLE001
                    st.error(str(exc))
                else:
                    cache = dict(st.session_state.get("fetched_models") or {})
                    cache[f"{role}:{provider}"] = models
                    st.session_state["fetched_models"] = cache
                    set_flash(f"Loaded {len(models)} models for {preset_label}.")
                    st.rerun()
    elif role == "embed":
        st.caption(
            "Offline hashing embedder with 768 dimensions. Good for small demos; use a hosted model for stronger semantic search."
        )

    if role == "embed":
        st.info(
            "Changing the embedding model changes the vector space. Re-index your documents on the Documents page after saving this choice."
        )
    if role == "llm" and provider == "anthropic":
        st.caption(
            "Claude uses the native Anthropic API. The model list comes from your account when you click Load models."
        )
    if provider in ("custom", "ollama") and preset.get("requires_key") is False:
        st.caption("API key is optional for this provider.")


def _render_storage(settings: Settings) -> None:
    st.caption(
        "Documents and chunk embeddings are stored here. SQLite works out of the box; PostgreSQL (for example Neon or Supabase) keeps data across deployments."
    )
    col_url, col_ws = st.columns([2, 1])
    with col_url:
        st.text_input(
            "Database URL",
            key="db_url",
            placeholder="sqlite:///data/raglite.sqlite",
            help="SQLite or PostgreSQL connection URL. For example: postgresql://user:password@host/db?sslmode=require",
        )
    with col_ws:
        st.text_input(
            "Workspace",
            key="workspace",
            placeholder="default",
            help="Documents are grouped by workspace name. Use the same name to return to them later.",
        )
    st.toggle(
        "Allow general-knowledge answers when nothing relevant is found",
        key="allow_general",
        help="Fallback answers are clearly labelled in Chat and are not taken from your documents.",
    )
    if st.button("Test database connection", key="db_test"):
        draft = build_settings()
        try:
            engine = store.get_engine(draft.db_url)
            docs = store.list_documents(engine, draft.workspace)
            st.success(
                f"Connected. {len(docs)} document(s) in workspace '{draft.workspace}'."
            )
        except Exception as exc:  # noqa: BLE001
            st.error(f"Database connection failed: {exc}")
    st.caption(
        "Tip: use a PostgreSQL URL to keep your knowledge base when the app restarts. Never commit database credentials."
    )


def render_settings() -> None:
    render_page_head(
        "Setup",
        "Providers & settings",
        "Bring your own provider for chat, embeddings and reranking. Mix them freely — nothing is locked to a single vendor.",
    )
    settings = build_settings()
    problems = settings.missing_settings()
    if problems:
        st.warning("Some settings are still missing: " + " ".join(problems))
    else:
        st.success(
            f"Ready. Answers: {settings.provider_label('llm')} · Embeddings: {settings.provider_label('embed')} · Reranker: {settings.provider_label('rerank')}"
        )

    _render_keys_section()
    st.write("")

    tabs = st.tabs(["Answer model", "Embeddings", "Reranker", "Storage & workspace"])
    with tabs[0]:
        _render_provider_and_model("llm", settings)
    with tabs[1]:
        _render_provider_and_model("embed", settings)
    with tabs[2]:
        _render_provider_and_model("rerank", settings)
    with tabs[3]:
        _render_storage(settings)

    st.caption(
        "Settings apply immediately and stay for this browser session. On Streamlit Cloud, put API keys and DATABASE_URL in app Secrets."
    )
