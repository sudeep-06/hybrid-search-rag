"""Prompt building and answer generation for grounded RAG answers."""

from __future__ import annotations

from typing import Any, Iterator

from . import providers
from .settings import Settings

RAG_SYSTEM_PROMPT = """
You are a friendly and knowledgeable assistant that provides complete and insightful answers.
Answer the user's question using only the context below.
When responding, you MUST NOT reference the existence of the context, directly or indirectly.
Instead, you MUST treat the context as if its contents are entirely part of your working memory.
Cite the numbered sources you used, for example [1] or [2].
If the context does not contain the answer, say that you could not find it in the provided documents.
""".strip()

GENERAL_SYSTEM_PROMPT = """
You are a helpful and concise AI assistant. When you don't know something, be honest about it.
Provide clear and accurate responses. If the question is not related to any specific document,
use your general knowledge to answer.
""".strip()


def format_sources(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Create UI-friendly source records from retrieval results."""
    sources: list[dict[str, Any]] = []
    for number, result in enumerate(results, start=1):
        text = str(result.get("text", ""))
        sources.append(
            {
                "number": number,
                "document": str(result.get("document", "Document")),
                "page": int(result.get("page", 0) or 0),
                "score": result.get("rerank_score", result.get("fused_score", 0.0)),
                "snippet": text[:280].strip(),
                "text": text,
            }
        )
    return sources


def build_context(results: list[dict[str, Any]]) -> str:
    blocks: list[str] = []
    for number, result in enumerate(results, start=1):
        document = str(result.get("document", "Document"))
        page = int(result.get("page", 0) or 0)
        text = str(result.get("text", "")).strip()
        blocks.append(f"[{number}] Source: {document} (page {page})\n{text}")
    return "\n\n".join(blocks)


def history_messages(
    history: list[dict[str, Any]], max_turns: int = 3
) -> list[dict[str, str]]:
    """Convert stored chat history into user/assistant messages."""
    messages: list[dict[str, str]] = []
    for item in (history or [])[-max_turns:]:
        question = str(item.get("question", "") or "").strip()
        answer = str(item.get("answer", "") or "").strip()
        if question and answer:
            messages.append({"role": "user", "content": question})
            messages.append({"role": "assistant", "content": answer})
    return messages


def build_rag_messages(
    query: str, results: list[dict[str, Any]], history: list[dict[str, Any]]
) -> list[dict[str, str]]:
    context = build_context(results)
    user_content = (
        "Context from the user's documents:\n\n"
        f"{context}\n\n"
        f"Question: {query}"
    )
    messages = history_messages(history)
    messages.append({"role": "user", "content": user_content})
    return messages


def build_general_messages(
    query: str, history: list[dict[str, Any]]
) -> list[dict[str, str]]:
    messages = history_messages(history)
    messages.append({"role": "user", "content": query})
    return messages


def stream_rag_answer(
    settings: Settings,
    query: str,
    results: list[dict[str, Any]],
    history: list[dict[str, Any]],
) -> Iterator[str]:
    """Stream an answer grounded in the provided retrieved chunks."""
    messages = build_rag_messages(query, results, history)
    return providers.stream_chat(settings, messages, system=RAG_SYSTEM_PROMPT)


def stream_general_answer(
    settings: Settings,
    query: str,
    history: list[dict[str, Any]],
) -> Iterator[str]:
    """Stream a general-knowledge fallback answer with the configured LLM."""
    messages = build_general_messages(query, history)
    return providers.stream_chat(settings, messages, system=GENERAL_SYSTEM_PROMPT)
