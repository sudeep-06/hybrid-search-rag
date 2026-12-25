"""Provider-agnostic clients for chat, embeddings and reranking."""

from __future__ import annotations

from typing import Any, Iterator

import requests

from .embeddings import local_embed
from .settings import Settings
from .text import tokenize


class ProviderError(RuntimeError):
    """A provider call failed; the message is safe to show to the user."""


def _short_error(exc: Exception, limit: int = 400) -> str:
    message = " ".join(str(exc).split())
    return message[:limit] + ("…" if len(message) > limit else "")


def _require_base_url(base_url: str, label: str) -> str:
    url = (base_url or "").strip()
    if not url:
        raise ProviderError(f"Add a base URL for {label} in Settings.")
    return url


# ---------------------------------------------------------------------------
# Chat / answer generation
# ---------------------------------------------------------------------------


def _clean_messages(messages: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Keep valid user/assistant turns and merge consecutive same-role turns."""
    cleaned: list[dict[str, str]] = []
    for message in messages:
        role = message.get("role")
        content = str(message.get("content") or "").strip()
        if role not in ("user", "assistant") or not content:
            continue
        if cleaned and cleaned[-1]["role"] == role:
            cleaned[-1]["content"] = f"{cleaned[-1]['content']}\n\n{content}"
        else:
            cleaned.append({"role": role, "content": content})
    while cleaned and cleaned[0]["role"] != "user":
        cleaned.pop(0)
    return cleaned


def _stream_anthropic(
    api_key: str, model: str, messages: list[dict[str, str]], system: str | None, max_tokens: int
) -> Iterator[str]:
    if not api_key:
        raise ProviderError("Add an API key for Anthropic (Claude) in Settings.")
    try:
        import anthropic
    except ImportError as exc:  # pragma: no cover - dependency is in requirements
        raise ProviderError("The anthropic package is not installed.") from exc

    clean = _clean_messages(messages)
    if not clean:
        raise ProviderError("No message to send.")
    kwargs: dict[str, Any] = {
        "model": model,
        "max_tokens": max_tokens,
        "messages": clean,
    }
    if system:
        kwargs["system"] = system
    try:
        client = anthropic.Anthropic(api_key=api_key, timeout=120.0)
        with client.messages.stream(**kwargs) as stream:
            for text in stream.text_stream:
                if text:
                    yield text
    except ProviderError:
        raise
    except Exception as exc:  # noqa: BLE001 - SDK raises many error types
        raise ProviderError(f"Anthropic request failed: {_short_error(exc)}") from exc


def _stream_openai_compatible(
    provider_id: str,
    label: str,
    api_key: str,
    base_url: str,
    model: str,
    messages: list[dict[str, str]],
    system: str | None,
    max_tokens: int,
) -> Iterator[str]:
    base_url = _require_base_url(base_url, label)
    try:
        from openai import OpenAI
    except ImportError as exc:  # pragma: no cover - dependency is in requirements
        raise ProviderError("The openai package is not installed.") from exc

    client_kwargs: dict[str, Any] = {
        "api_key": api_key or "not-needed",
        "base_url": base_url,
        "timeout": 120.0,
        "max_retries": 1,
    }
    if provider_id == "openrouter":
        client_kwargs["default_headers"] = {
            "HTTP-Referer": "https://github.com/sudeep-06/hybrid-search-rag",
            "X-Title": "Hybrid Search RAG",
        }
    client = OpenAI(**client_kwargs)

    payload_messages: list[dict[str, str]] = []
    if system:
        payload_messages.append({"role": "system", "content": system})
    payload_messages.extend(_clean_messages(messages))

    try:
        stream = client.chat.completions.create(
            model=model,
            messages=payload_messages,
            stream=True,
        )
        for event in stream:
            choices = getattr(event, "choices", None) or []
            if not choices:
                continue
            delta = getattr(choices[0], "delta", None)
            content = getattr(delta, "content", None)
            if content:
                yield content
    except ProviderError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise ProviderError(f"{label} request failed: {_short_error(exc)}") from exc


def stream_chat(
    settings: Settings,
    messages: list[dict[str, Any]],
    system: str | None = None,
    max_tokens: int = 2048,
) -> Iterator[str]:
    """Stream a chat completion from the configured provider."""
    provider = settings.provider_id("llm")
    preset = settings.provider_preset("llm")
    label = str(preset.get("label", provider))
    model = settings.effective_model("llm")
    if not model:
        raise ProviderError(f"Choose a model for {label} in Settings.")
    api_key = settings.effective_key("llm")
    if preset.get("requires_key") and not api_key:
        raise ProviderError(f"Add an API key for {label} in Settings.")

    if preset.get("compat") == "anthropic":
        yield from _stream_anthropic(api_key, model, messages, system, max_tokens)
        return
    yield from _stream_openai_compatible(
        provider,
        label,
        api_key,
        settings.effective_base_url("llm"),
        model,
        messages,
        system,
        max_tokens,
    )


def complete_chat(
    settings: Settings,
    messages: list[dict[str, Any]],
    system: str | None = None,
    max_tokens: int = 2048,
) -> str:
    return "".join(stream_chat(settings, messages, system=system, max_tokens=max_tokens))


# ---------------------------------------------------------------------------
# Embeddings
# ---------------------------------------------------------------------------


def _embed_openai_compatible(
    provider_id: str,
    label: str,
    api_key: str,
    base_url: str,
    model: str,
    texts: list[str],
    batch_size: int = 32,
    max_retries: int = 1,
) -> list[list[float]]:
    from openai import OpenAI

    client_kwargs: dict[str, Any] = {
        "api_key": api_key or "not-needed",
        "base_url": base_url,
        "timeout": 120.0,
        "max_retries": max_retries,
    }
    if provider_id == "openrouter":
        client_kwargs["default_headers"] = {
            "HTTP-Referer": "https://github.com/sudeep-06/hybrid-search-rag",
            "X-Title": "Hybrid Search RAG",
        }
    client = OpenAI(**client_kwargs)
    vectors: list[list[float]] = []
    for start in range(0, len(texts), batch_size):
        batch = texts[start : start + batch_size]
        try:
            response = client.embeddings.create(model=model, input=batch)
        except Exception as exc:  # noqa: BLE001
            raise ProviderError(f"{label} embedding request failed: {_short_error(exc)}") from exc
        data = list(getattr(response, "data", None) or [])
        data.sort(key=lambda item: getattr(item, "index", 0))
        batch_vectors = [list(map(float, item.embedding)) for item in data]
        if len(batch_vectors) != len(batch):
            raise ProviderError(
                f"{label} returned {len(batch_vectors)} embeddings for {len(batch)} inputs."
            )
        vectors.extend(batch_vectors)
    return vectors


def embed_texts(settings: Settings, texts: list[str]) -> list[list[float]]:
    """Embed a list of strings with the configured embedding provider."""
    if not texts:
        return []
    provider_id = settings.provider_id("embed")
    preset = settings.provider_preset("embed")
    label = str(preset.get("label", provider_id))
    if preset.get("compat") == "local":
        return local_embed(texts)

    model = settings.effective_model("embed")
    if not model:
        raise ProviderError(f"Choose an embedding model for {label} in Settings.")
    api_key = settings.effective_key("embed")
    if preset.get("requires_key") and not api_key:
        raise ProviderError(f"Add an API key for {label} embeddings in Settings.")
    base_url = _require_base_url(settings.effective_base_url("embed"), label)

    try:
        import openai  # noqa: F401
    except ImportError as exc:  # pragma: no cover
        raise ProviderError("The openai package is not installed.") from exc

    # Gemini Embedding 2 aggregates a batch into one embedding, so send one
    # input per request. gemini-embedding-001 supports batches.
    sequential = provider_id == "google" and "embedding-2" in model
    return _embed_openai_compatible(
        provider_id,
        label,
        api_key,
        base_url,
        model,
        texts,
        batch_size=1 if sequential else 32,
    )


# ---------------------------------------------------------------------------
# Reranking
# ---------------------------------------------------------------------------


def _builtin_rerank(
    query: str, candidates: list[dict[str, Any]], top_n: int
) -> list[dict[str, Any]]:
    query_terms = set(tokenize(query))
    query_phrase = " ".join((query or "").lower().split())
    bm25_values = [float(c.get("bm25_score", 0.0) or 0.0) for c in candidates]
    max_bm25 = max(bm25_values) if bm25_values else 0.0

    scored: list[dict[str, Any]] = []
    for candidate, bm25_value in zip(candidates, bm25_values):
        text_terms = set(tokenize(candidate.get("text", "")))
        coverage = (
            len(query_terms & text_terms) / len(query_terms) if query_terms else 0.0
        )
        bm25_norm = bm25_value / max_bm25 if max_bm25 > 0 else 0.0
        vector_value = min(1.0, max(0.0, float(candidate.get("vector_score", 0.0) or 0.0)))
        phrase_bonus = (
            0.08
            if len(query_phrase) > 3 and query_phrase in candidate.get("text", "").lower()
            else 0.0
        )
        score = 0.50 * coverage + 0.22 * bm25_norm + 0.20 * vector_value + phrase_bonus
        item = dict(candidate)
        item["lexical_coverage"] = round(coverage, 4)
        item["rerank_score"] = round(min(1.0, max(0.0, score)), 4)
        scored.append(item)

    scored.sort(
        key=lambda item: (item["rerank_score"], item.get("fused_score", 0.0)), reverse=True
    )
    return scored[:top_n]


def _api_rerank(
    provider_id: str,
    preset: dict[str, Any],
    api_key: str,
    base_url: str,
    model: str,
    query: str,
    texts: list[str],
    top_n: int,
) -> list[tuple[int, float]]:
    endpoint = str(preset.get("endpoint") or "/rerank")
    url = base_url.rstrip("/") + endpoint
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    if provider_id == "openrouter":
        headers["HTTP-Referer"] = "https://github.com/sudeep-06/hybrid-search-rag"
        headers["X-Title"] = "Hybrid Search RAG"
    payload = {
        "model": model,
        "query": query,
        "documents": texts,
        "top_n": top_n,
    }
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=60)
    except requests.RequestException as exc:
        raise ProviderError(f"Rerank request failed: {_short_error(exc)}") from exc
    if response.status_code >= 400:
        detail = ""
        try:
            body = response.json()
            detail = (
                (body.get("error") or {}).get("message")
                if isinstance(body.get("error"), dict)
                else body.get("error") or body.get("message") or ""
            )
        except Exception:  # noqa: BLE001
            detail = (response.text or "")[:200]
        raise ProviderError(
            f"Rerank request failed (HTTP {response.status_code}): {_short_error(Exception(str(detail)))}"
        )
    try:
        body = response.json()
    except Exception as exc:  # noqa: BLE001
        raise ProviderError("Rerank provider returned invalid JSON.") from exc

    results = body.get("results")
    if not isinstance(results, list):
        raise ProviderError("Rerank provider returned no results.")
    ranked: list[tuple[int, float]] = []
    for item in results:
        if not isinstance(item, dict):
            continue
        index = item.get("index")
        if index is None:
            document = item.get("document")
            text_value = document.get("text") if isinstance(document, dict) else document
            if isinstance(text_value, str) and text_value in texts:
                index = texts.index(text_value)
        if not isinstance(index, int) or index < 0 or index >= len(texts):
            continue
        score = item.get("relevance_score", item.get("score", 0.0))
        try:
            score_value = float(score)
        except (TypeError, ValueError):
            score_value = 0.0
        ranked.append((index, score_value))
    return ranked


def rerank_chunks(
    settings: Settings,
    query: str,
    candidates: list[dict[str, Any]],
    top_n: int = 5,
) -> tuple[list[dict[str, Any]], str | None, bool]:
    """Rerank candidates. Returns (results, warning, used_api).

    API rerankers fall back to the built-in reranker with a warning, so a
    transient provider problem never breaks answering.
    """
    if not candidates:
        return [], None, False
    top_n = max(1, int(top_n or 1))
    provider_id = settings.provider_id("rerank")
    preset = settings.provider_preset("rerank")

    if provider_id == "none":
        result = [dict(c) for c in candidates[:top_n]]
        for item in result:
            item["rerank_score"] = round(float(item.get("fused_score", 0.0)), 4)
        return result, None, False
    if provider_id == "builtin":
        return _builtin_rerank(query, candidates, top_n), None, False

    label = str(preset.get("label", provider_id))
    try:
        model = settings.effective_model("rerank")
        api_key = settings.effective_key("rerank")
        if not model:
            raise ProviderError(f"Choose a rerank model for {label}.")
        if preset.get("requires_key") and not api_key:
            raise ProviderError(f"Add an API key for {label}.")
        base_url = _require_base_url(settings.effective_base_url("rerank"), label)
        texts = [str(c.get("text", ""))[:4000] for c in candidates]
        ranked = _api_rerank(provider_id, preset, api_key, base_url, model, query, texts, top_n)
        results: list[dict[str, Any]] = []
        seen: set[int] = set()
        for index, score in ranked:
            if index in seen:
                continue
            seen.add(index)
            item = dict(candidates[index])
            item["rerank_score"] = round(score, 6)
            results.append(item)
            if len(results) >= top_n:
                break
        if not results:
            raise ProviderError("Rerank provider returned no usable results.")
        return results, None, True
    except Exception as exc:  # noqa: BLE001
        warning = f"{label} rerank failed: {_short_error(exc)} Used the built-in rerank instead."
        return _builtin_rerank(query, candidates, top_n), warning, False


# ---------------------------------------------------------------------------
# Model discovery
# ---------------------------------------------------------------------------


def _response_json(response: requests.Response) -> dict[str, Any]:
    if response.status_code >= 400:
        detail = ""
        try:
            body = response.json()
            if isinstance(body.get("error"), dict):
                detail = body["error"].get("message", "")
            else:
                detail = body.get("error") or body.get("detail") or body.get("message") or ""
        except Exception:  # noqa: BLE001
            detail = (response.text or "")[:200]
        raise ProviderError(
            f"Model list request failed (HTTP {response.status_code}): {detail or response.reason}"
        )
    try:
        data = response.json()
    except Exception as exc:  # noqa: BLE001
        raise ProviderError("Provider returned invalid JSON for the model list.") from exc
    return data if isinstance(data, dict) else {}


def fetch_models(settings: Settings, role: str) -> list[str]:
    """Fetch available model ids for a role ("llm", "embed" or "rerank")."""
    provider_id = settings.provider_id(role)
    preset = settings.provider_preset(role)
    presets_list = [str(m) for m in preset.get("models", [])]
    label = str(preset.get("label", provider_id))

    if provider_id in ("local", "builtin", "none"):
        return presets_list
    if role == "rerank" and provider_id in ("jina", "voyage"):
        return presets_list

    api_key = settings.effective_key(role)
    if preset.get("requires_key") and not api_key:
        raise ProviderError(f"Add an API key for {label} first.")

    if role == "llm" and preset.get("compat") == "anthropic":
        try:
            import anthropic

            client = anthropic.Anthropic(api_key=api_key, timeout=30.0)
            page = client.models.list(limit=100)
            models = [str(item.id) for item in page.data if getattr(item, "id", None)]
        except Exception as exc:  # noqa: BLE001
            raise ProviderError(f"Anthropic model list failed: {_short_error(exc)}") from exc
        return models or presets_list

    if role == "rerank" and provider_id == "cohere":
        try:
            response = requests.get(
                "https://api.cohere.com/v1/models",
                headers={"Authorization": f"Bearer {api_key}"},
                params={"page_size": 1000},
                timeout=20,
            )
            body = _response_json(response)
            models = [
                str(item.get("name"))
                for item in body.get("models", [])
                if isinstance(item, dict) and "rerank" in str(item.get("name", "")).lower()
            ]
            return sorted(set(models)) or presets_list
        except ProviderError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise ProviderError(f"Cohere model list failed: {_short_error(exc)}") from exc

    base_url = settings.effective_base_url(role)
    if not base_url:
        raise ProviderError(f"Add a base URL for {label} first.")
    url = base_url.rstrip("/") + "/models"
    if provider_id == "openrouter":
        if role == "embed":
            url = base_url.rstrip("/") + "/embeddings/models"
        elif role == "rerank":
            url = base_url.rstrip("/") + "/rerank/models"
    headers = {"Accept": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    try:
        response = requests.get(url, headers=headers, timeout=20)
    except requests.RequestException as exc:
        raise ProviderError(f"Could not reach {label}: {_short_error(exc)}") from exc
    body = _response_json(response)

    raw_models: list[str] = []
    for key in ("data", "models"):
        entries = body.get(key)
        if isinstance(entries, list):
            for entry in entries:
                if isinstance(entry, dict):
                    name = entry.get("id") or entry.get("name") or entry.get("model")
                    if name:
                        raw_models.append(str(name))
                elif isinstance(entry, str):
                    raw_models.append(entry)
            if raw_models:
                break

    if provider_id == "google":
        raw_models = [
            name.split("/", 1)[1] if name.startswith("models/") else name
            for name in raw_models
        ]

    models = sorted({name for name in raw_models if name})

    if role == "embed" and provider_id != "openrouter":
        filtered = [name for name in models if "embed" in name.lower()]
        if provider_id == "google" or provider_id == "openai" or provider_id == "mistral":
            models = filtered
        elif filtered:
            models = filtered
    elif role == "llm":
        excluded = (
            "embed",
            "whisper",
            "tts",
            "audio",
            "speech",
            "transcribe",
            "realtime",
            "image",
            "dall-e",
            "moderation",
            "guard",
        )
        filtered = [
            name for name in models if not any(word in name.lower() for word in excluded)
        ]
        if filtered:
            models = filtered

    return models[:500] or presets_list
