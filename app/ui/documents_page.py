"""Documents page: upload, process, list, re-index and delete PDFs."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import streamlit as st

from app import providers, store
from app.ingest import chunk_pages, extract_pdf
from app.settings import Settings
from .common import build_settings, esc, go, render_empty_card, render_page_head, set_flash


def _format_created(value: Any) -> str:
    if isinstance(value, datetime):
        return value.strftime("%b %d, %Y")
    return str(value or "")


def _engine_or_error(settings: Settings):
    try:
        return store.get_engine(settings.db_url)
    except Exception as exc:  # noqa: BLE001
        st.error(f"Database connection failed: {exc}")
        return None


def _render_stats(settings: Settings, docs: list[dict[str, Any]]) -> None:
    total_chunks = sum(int(doc.get("chunk_count") or 0) for doc in docs)
    st.markdown(
        f"""
<div class="stat-grid">
  <div class="stat-card"><div class="stat-label">Documents</div><div class="stat-value">{len(docs)}</div><div class="stat-sub">in workspace “{esc(settings.workspace)}”</div></div>
  <div class="stat-card"><div class="stat-label">Searchable chunks</div><div class="stat-value">{total_chunks}</div><div class="stat-sub">each with a vector and keywords</div></div>
  <div class="stat-card"><div class="stat-label">Embedding model</div><div class="stat-value" style="font-size:1.05rem">{esc(settings.effective_embed_model())}</div><div class="stat-sub">{esc(settings.provider_label("embed"))}</div></div>
  <div class="stat-card"><div class="stat-label">Reranker</div><div class="stat-value" style="font-size:1.05rem">{esc(settings.effective_rerank_model())}</div><div class="stat-sub">{esc(settings.provider_label("rerank"))}</div></div>
</div>
""",
        unsafe_allow_html=True,
    )


def _process_uploads(settings: Settings, engine, files: list[Any]) -> None:
    progress = st.progress(0.0, text="Preparing…")
    status = st.empty()
    successes: list[str] = []
    failures: list[str] = []
    total = max(1, len(files))

    for index, uploaded in enumerate(files):
        name = str(getattr(uploaded, "name", "document.pdf"))
        status.info(f"Processing {name}…")
        try:
            data = uploaded.getvalue()
            if not data:
                raise ValueError("The file is empty.")
            pages = extract_pdf(data, name)
            chunks_list = chunk_pages(pages)
            if not chunks_list:
                raise ValueError("No text chunks could be created from this PDF.")
            status.info(
                f"Embedding {len(chunks_list)} chunks from {name} with {settings.effective_embed_model()}…"
            )
            vectors = providers.embed_texts(settings, [chunk.text for chunk in chunks_list])
            store.add_document(
                engine,
                workspace=settings.workspace,
                name=name,
                pages=len(pages),
                chunks_list=chunks_list,
                vectors=vectors,
                signature=settings.embedding_signature,
                size=len(data),
            )
            successes.append(f"{name} ({len(chunks_list)} chunks)")
        except Exception as exc:  # noqa: BLE001
            failures.append(f"{name}: {exc}")
        progress.progress((index + 1) / total, text=f"Processed {index + 1} of {len(files)}")

    progress.empty()
    status.empty()

    if successes:
        set_flash("Added: " + "; ".join(successes), "success")
    if failures:
        message = "Could not process: " + " | ".join(failures)
        set_flash(message, "error" if not successes else "warning")


def _reindex_documents(settings: Settings, engine, docs: list[dict[str, Any]]) -> None:
    progress = st.progress(0.0, text="Re-indexing…")
    status = st.empty()
    failures: list[str] = []
    done = 0
    total = max(1, len(docs))
    for doc in docs:
        doc_id = int(doc["id"])
        name = str(doc.get("name", "Document"))
        status.info(f"Re-indexing {name} with {settings.effective_embed_model()}…")
        try:
            rows = store.document_chunks(engine, settings.workspace, doc_id)
            if not rows:
                continue
            vectors = providers.embed_texts(settings, [str(row["text"]) for row in rows])
            store.update_document_embeddings(
                engine, settings.workspace, doc_id, vectors, settings.embedding_signature
            )
            done += 1
        except Exception as exc:  # noqa: BLE001
            failures.append(f"{name}: {exc}")
        progress.progress((done + len(failures)) / total, text=f"Re-indexed {done} of {len(docs)}")
    progress.empty()
    status.empty()
    if done:
        set_flash(f"Re-indexed {done} document(s) with {settings.effective_embed_model()}.", "success")
    if failures:
        set_flash("Re-index failed for: " + " | ".join(failures), "error" if not done else "warning")


def render_documents() -> None:
    render_page_head(
        "Knowledge base",
        "Your documents",
        "Upload PDFs, build the hybrid index, and keep your sources ready for questions.",
    )
    settings = build_settings()
    engine = _engine_or_error(settings)
    if engine is None:
        return

    embed_problems = settings.missing_settings(("embed",))
    if embed_problems:
        st.warning("The embedding model is not ready: " + " ".join(embed_problems))
        if st.button("Open Settings", key="docs_open_settings", type="primary"):
            go("settings")
        _render_stats(settings, [])
        return

    try:
        docs = store.list_documents(engine, settings.workspace)
    except Exception as exc:  # noqa: BLE001
        st.error(f"Could not read documents: {exc}")
        return

    _render_stats(settings, docs)

    # --- Upload --------------------------------------------------------------
    with st.container(border=True):
        st.markdown("#### Add PDF documents")
        st.caption(
            "Text is extracted page by page, split into overlapping chunks, and embedded with the current embedding model. Scanned PDFs need OCR first."
        )
        files = st.file_uploader(
            "Upload PDF documents",
            type=["pdf"],
            accept_multiple_files=True,
            key=f"pdf_uploader_{st.session_state.uploader_nonce}",
            label_visibility="collapsed",
        )
        if files:
            st.caption(f"{len(files)} file(s) selected.")
            if st.button(
                "Add to knowledge base", key="ingest_button", type="primary"
            ):
                _process_uploads(settings, engine, list(files))
                st.session_state.uploader_nonce = int(
                    st.session_state.get("uploader_nonce", 0)
                ) + 1
                st.rerun()
        else:
            st.caption(
                f"Embedding with {esc(settings.provider_label('embed'))} · {esc(settings.effective_embed_model())}"
            )

    # --- Re-index banner -------------------------------------------------------
    stale_docs = [
        doc
        for doc in docs
        if str(doc.get("embedding_signature")) != settings.embedding_signature
    ]
    if stale_docs:
        with st.container(border=True):
            st.markdown("#### Re-index needed")
            st.warning(
                f"{len(stale_docs)} document(s) were indexed with another embedding model and are not searched right now. Re-index them with {settings.effective_embed_model()} ({settings.provider_label('embed')})."
            )
            if st.button(
                "Re-index documents", key="reindex_button", type="primary"
            ):
                _reindex_documents(settings, engine, stale_docs)
                st.rerun()

    # --- Document list ---------------------------------------------------------
    if not docs:
        render_empty_card(
            "No documents yet",
            "Upload one or more PDF files above and press “Add to knowledge base”. Then open Chat to ask questions with sources.",
        )
        st.stop()
        return

    st.markdown("#### In this workspace")
    for doc in docs:
        doc_id = int(doc["id"])
        is_stale = str(doc.get("embedding_signature")) != settings.embedding_signature
        meta = (
            f"{int(doc.get('pages') or 0)} pages · {int(doc.get('chunk_count') or 0)} chunks · "
            f"indexed {_format_created(doc.get('created_at'))} · {doc.get('embedding_signature')}"
        )
        with st.container(border=True):
            cols = st.columns([5.2, 1.5, 0.9], vertical_alignment="center")
            with cols[0]:
                st.markdown(
                    f'<div class="doc-name">{esc(doc.get("name"))}</div>'
                    f'<div class="doc-meta">{esc(meta)}</div>',
                    unsafe_allow_html=True,
                )
            with cols[1]:
                if is_stale:
                    st.markdown(
                        '<span class="badge warn">Needs re-index</span>',
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        '<span class="badge ok">Indexed</span>', unsafe_allow_html=True
                    )
            with cols[2]:
                if st.button(
                    "Delete", key=f"delete_doc_{doc_id}", width="stretch"
                ):
                    store.delete_document(engine, settings.workspace, doc_id)
                    set_flash(f"Deleted {doc.get('name')}.", "info")
                    st.rerun()

    col_a, col_b, _ = st.columns([1.15, 1.15, 3.4], vertical_alignment="center")
    with col_a:
        if st.button("Open Chat", key="docs_open_chat", type="primary", width="stretch"):
            go("chat")
    with col_b:
        with st.popover("Delete all", width="stretch"):
            st.write(
                f"This deletes every document and chunk in workspace “{settings.workspace}”. This cannot be undone."
            )
            if st.button("Confirm delete all", key="confirm_delete_all", type="primary"):
                removed = store.delete_all_documents(engine, settings.workspace)
                set_flash(f"Deleted {removed} document(s).", "info")
                st.rerun()
