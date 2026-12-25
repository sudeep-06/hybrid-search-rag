"""Unit tests for the provider-agnostic RAG core."""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest

from app import providers, rag, retrieval, store
from app.embeddings import local_embed, local_embed_one
from app.ingest import Chunk, chunk_pages, chunk_text, clean_text
from app.settings import Settings


def make_settings(**overrides) -> Settings:
    base = dict(
        llm_provider="openrouter",
        llm_key="test-key",
        llm_model="openai/gpt-6.2-sol",
        embed_provider="local",
        rerank_provider="builtin",
    )
    base.update(overrides)
    return Settings(**base)


# ---------------------------------------------------------------------------
# Settings and provider flexibility
# ---------------------------------------------------------------------------


def test_default_settings_use_local_embedding_and_builtin_rerank():
    settings = Settings(llm_provider="openai", llm_key="sk-test")
    assert settings.provider_id("llm") == "openai"
    assert settings.effective_model("llm") == "gpt-6.2-sol"
    assert settings.provider_id("embed") == "local"
    assert settings.embedding_signature == "local:hash-768"
    assert settings.missing_settings() == []


def test_any_provider_combination_is_valid():
    for provider, key in [
        ("openrouter", "k"),
        ("openai", "k"),
        ("anthropic", "k"),
        ("google", "k"),
        ("groq", "k"),
        ("mistral", "k"),
        ("deepseek", "k"),
        ("xai", "k"),
        ("together", "k"),
    ]:
        settings = Settings(llm_provider=provider, llm_key=key)
        assert settings.missing_settings() == [], provider
        if provider == "anthropic":
            # Claude uses the native Anthropic SDK, not an OpenAI base URL.
            assert settings.effective_llm_base_url() == ""
        else:
            assert settings.effective_llm_base_url().startswith("http")


def test_missing_settings_report_keys_and_custom_base_url():
    settings = Settings(llm_provider="openai", llm_key="")
    problems = settings.missing_settings()
    assert any("OpenAI" in problem and "API key" in problem for problem in problems)

    custom = Settings(
        llm_provider="custom",
        llm_model="my-model",
        llm_base_url="http://localhost:9000/v1",
        embed_provider="custom",
        embed_model="my-embed",
        embed_base_url="http://localhost:9000/v1",
    )
    assert custom.missing_settings() == []

    missing_url = Settings(llm_provider="custom", llm_model="my-model")
    assert any("base URL" in problem for problem in missing_url.missing_settings())


def test_ollama_and_custom_do_not_require_keys():
    assert Settings(llm_provider="ollama").missing_settings() == []
    assert Settings(llm_provider="ollama").effective_llm_base_url() == "http://localhost:11434/v1"


# ---------------------------------------------------------------------------
# Ingestion
# ---------------------------------------------------------------------------


def test_clean_text_collapses_whitespace():
    assert clean_text("Hello\r\n  world\t\tagain") == "Hello\nworld again"
    assert clean_text("  a  b  ") == "a b"


def test_chunk_text_limits_and_overlap():
    sentence = "Hybrid search combines keyword matching with semantic vectors."
    text = " ".join([sentence] * 80)
    chunks = chunk_text(text, max_chars=400, overlap=80)
    assert len(chunks) > 3
    assert all(chunk.strip() for chunk in chunks)
    assert all(len(chunk) <= 500 for chunk in chunks)
    # Consecutive chunks share some text because of the overlap.
    assert chunks[0][-30:] in chunks[1] or chunks[0][-20:] in chunks[1]


def test_chunk_text_handles_long_unbroken_text():
    text = "a" * 2500
    chunks = chunk_text(text, max_chars=500, overlap=50)
    assert len(chunks) >= 5
    assert all(len(chunk) <= 550 for chunk in chunks)


def test_chunk_pages_keeps_page_numbers():
    pages = [(1, "First page sentence. " * 60), (2, "Second page sentence. " * 20)]
    chunks = chunk_pages(pages, max_chars=500, overlap=50)
    assert {chunk.page for chunk in chunks} == {1, 2}
    assert [chunk.index for chunk in chunks] == list(range(len(chunks)))


# ---------------------------------------------------------------------------
# Offline embeddings
# ---------------------------------------------------------------------------


def test_local_embeddings_are_deterministic_and_normalised():
    first = local_embed_one("Hybrid retrieval with reranking")
    second = local_embed_one("Hybrid retrieval with reranking")
    assert first == second
    assert len(first) == 768
    assert pytest.approx(float(np.linalg.norm(first)), rel=1e-6) == 1.0
    assert local_embed([]) == []


def test_local_embeddings_prefer_related_text():
    query = "hybrid search combines keyword and vector retrieval"
    related = "Keyword search and vector retrieval are combined in hybrid search."
    unrelated = "Bananas grow in tropical climates and are yellow when ripe."
    query_vec = np.array(local_embed_one(query))
    related_vec = np.array(local_embed_one(related))
    unrelated_vec = np.array(local_embed_one(unrelated))
    assert float(query_vec @ related_vec) > float(query_vec @ unrelated_vec)


# ---------------------------------------------------------------------------
# Retrieval primitives
# ---------------------------------------------------------------------------


def test_bm25_ranks_matching_document_first():
    from collections import Counter

    from app.text import tokenize

    docs = [
        "Bananas are yellow fruits that grow in tropical climates.",
        "Hybrid search combines keyword retrieval with vector retrieval and reranking.",
        "The Pacific Ocean is the largest ocean on Earth.",
    ]
    counters = [Counter(tokenize(doc)) for doc in docs]
    lengths = [len(tokenize(doc)) for doc in docs]
    scores = retrieval.bm25_scores(tokenize("hybrid keyword retrieval"), counters, lengths)
    assert int(np.argmax(scores)) == 1
    assert scores[1] > 0 and scores[0] == 0


def test_reciprocal_rank_fusion_prefers_consensus():
    fused = retrieval.reciprocal_rank_fusion([[0, 1, 2], [1, 2, 0]])
    assert fused[1] > fused[0]
    assert fused[1] > fused[2]


def test_cosine_scores_handles_zero_vectors():
    matrix = np.array([[1.0, 0.0], [0.0, 1.0], [0.0, 0.0]])
    sims = retrieval.cosine_scores([1.0, 0.0], matrix)
    assert sims.tolist() == [1.0, 0.0, 0.0]


# ---------------------------------------------------------------------------
# Storage + hybrid search
# ---------------------------------------------------------------------------


def _seed_documents(engine, workspace="test", settings=None):
    settings = settings or make_settings()
    docs = {
        "hybrid.pdf": [
            "Hybrid search combines BM25 keyword retrieval with dense vector retrieval.",
            "The results of both searches are fused with Reciprocal Rank Fusion and then reranked.",
            "Reranking puts the most relevant passages first so the language model sees better context.",
        ],
        "bananas.pdf": [
            "Bananas are yellow fruits that grow in tropical climates.",
            "A banana contains potassium and dietary fibre.",
        ],
    }
    for name, paragraphs in docs.items():
        chunks_list = [
            Chunk(index=i, page=i + 1, text=text) for i, text in enumerate(paragraphs)
        ]
        vectors = providers.embed_texts(
            settings, [chunk.text for chunk in chunks_list]
        )
        store.add_document(
            engine,
            workspace=workspace,
            name=name,
            pages=len(paragraphs),
            chunks_list=chunks_list,
            vectors=vectors,
            signature=settings.embedding_signature,
            size=1000,
        )


def test_store_add_list_delete_and_signature_filter(tmp_path):
    engine = store.get_engine(f"sqlite:///{tmp_path}/kb.sqlite")
    settings = make_settings()
    _seed_documents(engine, workspace="alpha", settings=settings)

    docs = store.list_documents(engine, "alpha")
    assert len(docs) == 2
    assert all(doc["chunk_count"] > 0 for doc in docs)
    assert store.list_documents(engine, "beta") == []
    assert len(store.fetch_chunks(engine, "alpha", settings.embedding_signature)) >= 5
    assert store.fetch_chunks(engine, "alpha", "other:model") == []
    assert store.signature_counts(engine, "alpha") == {"local:hash-768": 2}

    doc_id = docs[0]["id"]
    assert store.delete_document(engine, "alpha", doc_id) is True
    assert len(store.list_documents(engine, "alpha")) == 1
    assert store.delete_document(engine, "alpha", 99999) is False


def test_hybrid_search_finds_relevant_document_with_sources(tmp_path):
    engine = store.get_engine(f"sqlite:///{tmp_path}/kb.sqlite")
    settings = make_settings()
    _seed_documents(engine, workspace="test", settings=settings)

    results, diagnostics = retrieval.hybrid_search(
        engine,
        "test",
        "How does hybrid search combine keyword and vector retrieval?",
        settings,
    )
    assert diagnostics["relevant"] is True
    assert diagnostics["warnings"] == []
    assert diagnostics["chunks_searched"] >= 5
    assert results
    assert results[0]["document"] == "hybrid.pdf"
    assert results[0]["page"] == 1
    assert "rerank_score" in results[0]
    assert len(results) <= settings.max_contexts

    sources = rag.format_sources(results)
    assert sources[0]["number"] == 1
    assert sources[0]["document"] == "hybrid.pdf"
    assert "page" in sources[0]


def test_hybrid_search_warns_on_embedding_signature_mismatch(tmp_path):
    engine = store.get_engine(f"sqlite:///{tmp_path}/kb.sqlite")
    _seed_documents(engine, workspace="test")
    # Pretend the user switched to an OpenAI embedder without re-indexing.
    settings = make_settings(
        embed_provider="openai",
        embed_model="text-embedding-3-small",
        embed_key="sk-test",
    )
    results, diagnostics = retrieval.hybrid_search(
        engine, "test", "What is hybrid search?", settings
    )
    assert results == []
    assert any("Re-index" in warning or "re-index" in warning for warning in diagnostics["warnings"])


def test_reindex_updates_document_signature(tmp_path):
    engine = store.get_engine(f"sqlite:///{tmp_path}/kb.sqlite")
    settings = make_settings()
    _seed_documents(engine, workspace="test", settings=settings)
    docs = store.list_documents(engine, "test")
    doc = docs[0]
    rows = store.document_chunks(engine, "test", doc["id"])
    vectors = local_embed([row["text"] for row in rows])
    assert store.update_document_embeddings(
        engine, "test", doc["id"], vectors, "local:hash-768-v2"
    )
    assert store.documents_needing_reindex(engine, "test", "local:hash-768-v2") == [
        d for d in store.list_documents(engine, "test") if d["id"] != doc["id"]
    ]


# ---------------------------------------------------------------------------
# Reranking
# ---------------------------------------------------------------------------


def test_builtin_rerank_prefers_best_lexical_and_vector_match():
    candidates = [
        {"text": "Bananas are yellow.", "fused_score": 0.03, "bm25_score": 0.0, "vector_score": 0.0},
        {"text": "Hybrid search fuses keyword and vector retrieval.", "fused_score": 0.02, "bm25_score": 2.0, "vector_score": 0.9},
    ]
    results, warning, used_api = providers.rerank_chunks(
        make_settings(), "hybrid search keyword vector", candidates, top_n=2
    )
    assert warning is None
    assert used_api is False
    assert results[0]["text"].startswith("Hybrid search")


def test_rerank_none_mode_keeps_fused_order():
    candidates = [
        {"text": "first", "fused_score": 0.9},
        {"text": "second", "fused_score": 0.1},
    ]
    results, warning, used_api = providers.rerank_chunks(
        make_settings(rerank_provider="none"), "query", candidates, top_n=1
    )
    assert warning is None and used_api is False
    assert [item["text"] for item in results] == ["first"]
    assert results[0]["rerank_score"] == 0.9


def test_cohere_rerank_uses_rest_api_and_maps_results(monkeypatch):
    captured = {}

    class FakeResponse:
        status_code = 200

        def json(self):
            return {
                "results": [
                    {"index": 1, "relevance_score": 0.93},
                    {"index": 0, "relevance_score": 0.21},
                ]
            }

    def fake_post(url, headers=None, json=None, timeout=None):
        captured.update({"url": url, "headers": headers, "json": json})
        return FakeResponse()

    monkeypatch.setattr(providers.requests, "post", fake_post)
    settings = make_settings(rerank_provider="cohere", rerank_key="cohere-key")
    candidates = [
        {"text": "Bananas are yellow.", "fused_score": 0.5},
        {"text": "Hybrid search combines retrieval methods.", "fused_score": 0.4},
    ]
    results, warning, used_api = providers.rerank_chunks(
        settings, "how does hybrid search work", candidates, top_n=2
    )
    assert warning is None and used_api is True
    assert captured["url"] == "https://api.cohere.com/v2/rerank"
    assert captured["headers"]["Authorization"] == "Bearer cohere-key"
    assert captured["json"]["model"] == "rerank-v5.0-pro"
    assert results[0]["text"].startswith("Hybrid search")
    assert results[0]["rerank_score"] == 0.93


def test_rerank_api_failure_falls_back_to_builtin(monkeypatch):
    def fake_post(*args, **kwargs):
        raise providers.requests.RequestException("network down")

    monkeypatch.setattr(providers.requests, "post", fake_post)
    settings = make_settings(rerank_provider="openrouter", rerank_key="or-key")
    candidates = [
        {"text": "Bananas are yellow.", "fused_score": 0.4, "bm25_score": 0.0, "vector_score": 0.0},
        {"text": "Hybrid search reranking example.", "fused_score": 0.3, "bm25_score": 1.0, "vector_score": 0.5},
    ]
    results, warning, used_api = providers.rerank_chunks(
        settings, "hybrid reranking", candidates, top_n=2
    )
    assert used_api is False
    assert warning and "network down" in warning
    assert results[0]["text"].startswith("Hybrid search")


# ---------------------------------------------------------------------------
# Chat streaming with each SDK shape
# ---------------------------------------------------------------------------


def test_openai_compatible_stream(monkeypatch):
    calls = {"init": [], "create": []}

    class FakeOpenAI:
        def __init__(self, **kwargs):
            calls["init"].append(kwargs)

            class Completions:
                def create(self, **create_kwargs):
                    calls["create"].append(create_kwargs)
                    events = []
                    for text in ["Hybrid ", "answer", None]:
                        delta = SimpleNamespace(content=text)
                        events.append(SimpleNamespace(choices=[SimpleNamespace(delta=delta)]))
                    return iter(events)

            self.chat = SimpleNamespace(completions=Completions())

    import openai

    monkeypatch.setattr(openai, "OpenAI", FakeOpenAI)
    settings = make_settings(llm_provider="openrouter", llm_key="or-key")
    text = providers.complete_chat(
        settings,
        [{"role": "user", "content": "Hi"}],
        system="Be brief.",
    )
    assert text == "Hybrid answer"
    assert calls["init"][0]["base_url"] == "https://openrouter.ai/api/v1"
    assert calls["create"][0]["model"] == "openai/gpt-6.2-sol"
    assert calls["create"][0]["messages"][0] == {"role": "system", "content": "Be brief."}
    assert "HTTP-Referer" in calls["init"][0]["default_headers"]


def test_anthropic_stream_without_temperature(monkeypatch):
    recorded = {}

    class FakeStream:
        text_stream = iter(["Claude ", "answer"])

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    class FakeMessages:
        def stream(self, **kwargs):
            recorded.update(kwargs)
            return FakeStream()

    class FakeAnthropic:
        def __init__(self, **kwargs):
            recorded["client"] = kwargs
            self.messages = FakeMessages()

    import anthropic

    monkeypatch.setattr(anthropic, "Anthropic", FakeAnthropic)
    settings = make_settings(llm_provider="anthropic", llm_key="ant-key", llm_model="")
    text = providers.complete_chat(
        settings,
        [{"role": "user", "content": "Hi"}],
        system="Be brief.",
    )
    assert text == "Claude answer"
    assert recorded["model"] == "claude-sonnet-5-6"
    assert recorded["system"] == "Be brief."
    assert "temperature" not in recorded
    assert recorded["client"]["api_key"] == "ant-key"


def test_embedding_batches_and_google_embedding_2_is_sequential(monkeypatch):
    calls = []

    class FakeOpenAI:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

            class Embeddings:
                def create(inner_self, model, input):
                    calls.append(list(input))
                    data = [
                        SimpleNamespace(index=i, embedding=[float(len(text)), 1.0])
                        for i, text in enumerate(input)
                    ]
                    return SimpleNamespace(data=list(reversed(data)))

            self.embeddings = Embeddings()

    import openai

    monkeypatch.setattr(openai, "OpenAI", FakeOpenAI)

    openai_settings = make_settings(
        embed_provider="openai",
        embed_model="text-embedding-3-small",
        embed_key="sk-test",
    )
    vectors = providers.embed_texts(openai_settings, ["one", "three", "longer text"])
    assert calls == [["one", "three", "longer text"]]
    assert vectors == [[3.0, 1.0], [5.0, 1.0], [11.0, 1.0]]

    calls.clear()
    google_settings = make_settings(
        embed_provider="google",
        embed_model="gemini-embedding-2",
        embed_key="g-key",
    )
    providers.embed_texts(google_settings, ["a", "bb"])
    assert calls == [["a"], ["bb"]]


def test_fetch_models_openrouter_embeddings_endpoint(monkeypatch):
    captured = {}

    class FakeResponse:
        status_code = 200

        def json(self):
            return {"data": [{"id": "openai/text-embedding-3-small"}, {"id": "qwen/qwen3-embedding-8b"}]}

    def fake_get(url, headers=None, timeout=None, params=None):
        captured["url"] = url
        captured["headers"] = headers
        return FakeResponse()

    monkeypatch.setattr(providers.requests, "get", fake_get)
    settings = make_settings(
        embed_provider="openrouter", embed_key="or-key", embed_model="openai/text-embedding-3-small"
    )
    models = providers.fetch_models(settings, "embed")
    assert captured["url"] == "https://openrouter.ai/api/v1/embeddings/models"
    assert captured["headers"]["Authorization"] == "Bearer or-key"
    assert models == ["openai/text-embedding-3-small", "qwen/qwen3-embedding-8b"]


# ---------------------------------------------------------------------------
# RAG prompt construction
# ---------------------------------------------------------------------------


def test_rag_messages_include_context_citations_and_history():
    results = [
        {"document": "hybrid.pdf", "page": 2, "text": "RRF fuses rankings."},
    ]
    history = [
        {"question": "Previous question", "answer": "Previous answer"},
    ]
    messages = rag.build_rag_messages("What does RRF do?", results, history)
    assert messages[0] == {"role": "user", "content": "Previous question"}
    assert messages[1] == {"role": "assistant", "content": "Previous answer"}
    assert "[1] Source: hybrid.pdf (page 2)" in messages[-1]["content"]
    assert "Question: What does RRF do?" in messages[-1]["content"]
    assert "[1]" in rag.RAG_SYSTEM_PROMPT

    fallback = rag.build_general_messages("What is the capital of France?", [])
    assert fallback == [{"role": "user", "content": "What is the capital of France?"}]


def test_empty_query_returns_no_results(tmp_path):
    engine = store.get_engine(f"sqlite:///{tmp_path}/kb.sqlite")
    results, diagnostics = retrieval.hybrid_search(
        engine, "test", "   ", make_settings()
    )
    assert results == []
    assert diagnostics["relevant"] is False
