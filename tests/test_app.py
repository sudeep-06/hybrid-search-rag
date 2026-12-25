"""UI smoke tests with Streamlit's AppTest."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

from app import providers, store
from app.embeddings import local_embed
from app.ingest import Chunk

APP_FILE = str(Path(__file__).resolve().parents[1] / "main.py")


def _new_app() -> AppTest:
    at = AppTest.from_file(APP_FILE, default_timeout=30)
    at.run()
    return at


def test_landing_page_renders_with_how_it_works_button():
    at = _new_app()
    assert not at.exception
    labels = [button.label for button in at.button]
    assert "How it works" in labels
    assert "Get started" in labels
    assert any("Answers you can" in markdown.value for markdown in at.markdown)


def test_how_it_works_dialog_opens_without_error():
    at = _new_app()
    at.button(key="hero_how_it_works").click().run()
    assert not at.exception
    all_text = " ".join(markdown.value for markdown in at.markdown)
    assert "From PDF to a grounded answer in five steps" in all_text
    assert "Grounded answer" in all_text


def test_navigation_reaches_all_pages():
    at = _new_app()

    at.button(key="nav_settings").click().run()
    assert not at.exception
    assert any(
        "Providers" in markdown.value and "settings" in markdown.value
        for markdown in at.markdown
    )
    assert len(at.selectbox) >= 3

    at.button(key="nav_documents").click().run()
    assert not at.exception
    assert any("Your documents" in markdown.value for markdown in at.markdown)

    at.button(key="nav_chat").click().run()
    assert not at.exception
    assert any("Chat" in markdown.value for markdown in at.markdown)

    at.button(key="nav_home").click().run()
    assert not at.exception
    assert any("Answers you can" in markdown.value for markdown in at.markdown)


def test_switching_provider_updates_model_and_shows_key_field():
    at = _new_app()
    at.button(key="nav_settings").click().run()
    assert not at.exception

    provider_box = at.selectbox(key="llm_provider")
    provider_box.set_value("anthropic").run()
    assert not at.exception
    assert at.session_state["llm_model"] == "claude-sonnet-5-6"
    # Anthropic requires a key, so the key field must be visible.
    assert any("Anthropic" in box.label for box in at.text_input)


def test_chat_answers_with_sources_using_configured_provider(monkeypatch, tmp_path):
    db_url = f"sqlite:///{tmp_path}/ui.sqlite"
    engine = store.get_engine(db_url)
    workspace = "uitest"
    chunks_list = [
        Chunk(index=0, page=1, text="Hybrid search fuses BM25 keyword retrieval with dense vector retrieval using RRF."),
        Chunk(index=1, page=2, text="A reranker orders the best passages before the model writes an answer."),
    ]
    store.add_document(
        engine,
        workspace=workspace,
        name="hybrid.pdf",
        pages=2,
        chunks_list=chunks_list,
        vectors=local_embed([chunk.text for chunk in chunks_list]),
        signature="local:hash-768",
        size=100,
    )

    def fake_stream_chat(settings, messages, system=None, max_tokens=2048):
        yield "Hybrid search fuses keyword and vector results [1]."

    monkeypatch.setattr(providers, "stream_chat", fake_stream_chat)

    at = AppTest.from_file(APP_FILE, default_timeout=30)
    at.session_state["db_url"] = db_url
    at.session_state["workspace"] = workspace
    at.session_state["llm_provider"] = "openrouter"
    at.session_state["llm_model"] = "openai/gpt-6.2-sol"
    at.session_state["key_openrouter"] = "test-key"
    at.session_state["embed_provider"] = "local"
    at.session_state["rerank_provider"] = "builtin"
    at.session_state["page"] = "chat"
    at.run()
    assert not at.exception
    assert len(at.chat_input) == 1

    at.chat_input[0].set_value("How does hybrid search work?").run()
    assert not at.exception
    history = at.session_state["chat_history"]
    assert len(history) == 1
    entry = history[0]
    assert entry["mode"] == "grounded"
    assert "Hybrid search fuses keyword and vector results" in entry["answer"]
    assert entry["sources"] and entry["sources"][0]["document"] == "hybrid.pdf"
    assert entry["sources"][0]["page"] == 1
    all_text = " ".join(markdown.value for markdown in at.markdown)
    assert "Grounded in your documents" in all_text
    assert "Sources" in all_text or any("Sources" in exp.label for exp in at.expander)
