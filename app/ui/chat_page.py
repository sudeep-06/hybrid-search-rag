"""Chat page: ask questions, stream answers with sources."""

from __future__ import annotations

from typing import Any

import streamlit as st

from app import rag, retrieval, store
from app.settings import Settings
from .common import build_settings, esc, go, render_empty_card, render_page_head

MODE_BADGES = {
    "grounded": '<span class="mode-badge grounded">Grounded in your documents</span>',
    "general": '<span class="mode-badge general">General knowledge · not from your documents</span>',
    "none": '<span class="mode-badge general">No relevant documents found</span>',
    "error": '<span class="mode-badge error">Request failed</span>',
}


def _render_sources(sources: list[dict[str, Any]]) -> None:
    if not sources:
        return
    with st.expander(f"Sources · {len(sources)}", expanded=False):
        cards: list[str] = []
        for source in sources:
            score = source.get("score")
            score_text = ""
            if isinstance(score, (int, float)):
                score_text = f"score {float(score):.2f}"
            cards.append(
                '<div class="source-card">'
                '<div class="source-head">'
                f'<span class="source-num">{int(source.get("number", 0))}</span>'
                f'<span class="source-doc">{esc(source.get("document"))}</span>'
                f'<span class="source-page">Page {int(source.get("page", 0) or 0)}</span>'
                f'<span class="source-score">{esc(score_text)}</span>'
                "</div>"
                f'<div class="source-text">{esc(source.get("snippet"))}</div>'
                "</div>"
            )
        st.markdown("".join(cards), unsafe_allow_html=True)


def _render_history(history: list[dict[str, Any]]) -> None:
    for item in history:
        with st.chat_message("user"):
            st.markdown(str(item.get("question", "")))
        with st.chat_message("assistant"):
            mode = str(item.get("mode", "grounded"))
            st.markdown(MODE_BADGES.get(mode, MODE_BADGES["grounded"]), unsafe_allow_html=True)
            st.markdown(str(item.get("answer", "")))
            _render_sources(item.get("sources") or [])
            for warning in item.get("warnings") or []:
                st.caption(f"Note: {warning}")


def _init_workspace_chat(settings: Settings) -> None:
    if st.session_state.get("chat_workspace") != settings.workspace:
        st.session_state["chat_history"] = []
        st.session_state["chat_workspace"] = settings.workspace


def render_chat() -> None:
    render_page_head(
        "Ask your documents",
        "Chat",
        "Ask a question in plain language. Grounded answers cite the passages they used, with document and page.",
    )
    settings = build_settings()
    _init_workspace_chat(settings)

    try:
        engine = store.get_engine(settings.db_url)
    except Exception as exc:  # noqa: BLE001
        st.error(f"Database connection failed: {exc}")
        return

    config_problems = settings.missing_settings(("llm", "embed"))
    if config_problems:
        st.warning("Finish setup first: " + " ".join(config_problems))
        if st.button("Open Settings", key="chat_open_settings", type="primary"):
            go("settings")
        return

    try:
        docs = store.list_documents(engine, settings.workspace)
    except Exception as exc:  # noqa: BLE001
        st.error(f"Could not read documents: {exc}")
        return

    if not docs:
        render_empty_card(
            "No documents to ask about yet",
            "Add PDF documents in the Documents page first. They will be chunked, embedded and indexed for hybrid search.",
        )
        if st.button("Add documents", key="chat_go_documents", type="primary"):
            go("documents")
        return

    stale = [
        doc
        for doc in docs
        if str(doc.get("embedding_signature")) != settings.embedding_signature
    ]
    if stale:
        st.warning(
            f"{len(stale)} document(s) are indexed with another embedding model and will not be searched. Re-index them on the Documents page."
        )
        if st.button("Go to Documents", key="chat_go_reindex"):
            go("documents")

    # Status bar + clear chat
    col_status, col_clear = st.columns([5.4, 1.1], vertical_alignment="center")
    with col_status:
        st.markdown(
            '<div class="status-row">'
            f'<span class="status-pill"><span class="dot"></span>{esc(settings.provider_label("llm"))} · {esc(settings.effective_model("llm"))}</span>'
            f'<span class="status-pill"><span class="dot"></span>{len(docs)} document(s) in “{esc(settings.workspace)}”</span>'
            f'<span class="status-pill">Reranker: {esc(settings.provider_label("rerank"))}</span>'
            "</div>",
            unsafe_allow_html=True,
        )
    with col_clear:
        if st.button(
            "Clear chat",
            key="clear_chat",
            width="stretch",
            disabled=not bool(st.session_state.get("chat_history")),
        ):
            st.session_state["chat_history"] = []
            st.rerun()

    history = list(st.session_state.get("chat_history") or [])
    _render_history(history)

    if not history:
        render_empty_card(
            "Ask anything about your documents",
            "For example: “What are the main findings?” or “Summarise the section about pricing.” Answers show their sources below.",
        )

    prompt = st.chat_input("Ask a question about your documents…")
    if not prompt:
        return

    history_before = list(history)
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        badge_slot = st.empty()
        answer_slot = st.empty()
        badge_slot.markdown(MODE_BADGES["grounded"], unsafe_allow_html=True)
        answer_slot.markdown("_Searching your documents…_")

        mode = "error"
        try:
            results, diagnostics = retrieval.hybrid_search(
                engine, settings.workspace, prompt, settings
            )
            warnings = list(diagnostics.get("warnings") or [])
            relevant = bool(diagnostics.get("relevant")) and bool(results)

            if relevant:
                mode = "grounded"
                sources = rag.format_sources(results)
                badge_slot.markdown(MODE_BADGES["grounded"], unsafe_allow_html=True)
                stream = rag.stream_rag_answer(
                    settings, prompt, results, history_before
                )
            elif settings.allow_general:
                mode = "general"
                sources = []
                badge_slot.markdown(MODE_BADGES["general"], unsafe_allow_html=True)
                stream = rag.stream_general_answer(settings, prompt, history_before)
            else:
                mode = "none"
                sources = []
                badge_slot.markdown(MODE_BADGES["none"], unsafe_allow_html=True)
                stream = None
                full = (
                    "I could not find an answer to that in your documents. "
                    "Try rephrasing the question, adding more documents, or turn on "
                    "general-knowledge answers in Settings."
                )

            if stream is not None:
                answer_slot.markdown("_Thinking…_")
                full = ""
                try:
                    for token in stream:
                        full += token
                        answer_slot.markdown(f"{full}▌")
                except Exception as exc:  # noqa: BLE001
                    raise RuntimeError(str(exc)) from exc
                if not full.strip():
                    full = "_The model returned an empty answer._"
                answer_slot.markdown(full)
            else:
                answer_slot.markdown(full)

            for warning in warnings:
                st.caption(f"Note: {warning}")

            st.session_state["chat_history"] = history_before + [
                {
                    "question": prompt,
                    "answer": full,
                    "mode": mode,
                    "sources": sources,
                    "warnings": warnings,
                }
            ]
            st.rerun()
        except Exception as exc:  # noqa: BLE001
            error_message = str(exc)
            badge_slot.markdown(MODE_BADGES["error"], unsafe_allow_html=True)
            answer_slot.markdown(error_message)
            st.session_state["chat_history"] = history_before + [
                {
                    "question": prompt,
                    "answer": error_message,
                    "mode": "error",
                    "sources": [],
                    "warnings": [],
                }
            ]
            st.rerun()
