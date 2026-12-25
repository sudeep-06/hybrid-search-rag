"""Hybrid retrieval: BM25 keyword search + vector search fused with RRF."""

from __future__ import annotations

import math
from collections import Counter
from typing import Any, Sequence

import numpy as np
from sqlalchemy.engine import Engine

from . import providers, store
from .settings import Settings
from .text import tokenize


def bm25_scores(
    query_terms: Sequence[str],
    doc_counters: Sequence[Counter[str]],
    doc_lengths: Sequence[int],
    k1: float = 1.5,
    b: float = 0.75,
) -> np.ndarray:
    """Okapi BM25 scores for every document (Counter of terms)."""
    n_docs = len(doc_counters)
    scores = np.zeros(n_docs, dtype=float)
    if n_docs == 0 or not query_terms:
        return scores

    avg_length = (sum(doc_lengths) / n_docs) if n_docs else 0.0
    if avg_length <= 0:
        return scores

    doc_freq: Counter[str] = Counter()
    for counter in doc_counters:
        for term in counter.keys():
            doc_freq[term] += 1

    for term in set(query_terms):
        df = doc_freq.get(term, 0)
        if df == 0:
            continue
        idf = math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))
        for index, counter in enumerate(doc_counters):
            tf = counter.get(term, 0)
            if tf == 0:
                continue
            denom = tf + k1 * (1.0 - b + b * doc_lengths[index] / avg_length)
            scores[index] += idf * (tf * (k1 + 1.0)) / denom
    return scores


def cosine_scores(query_vec: Sequence[float], matrix: np.ndarray) -> np.ndarray:
    """Cosine similarity between one query vector and a matrix of vectors."""
    if matrix.size == 0:
        return np.zeros(0, dtype=float)
    query_array = np.asarray(query_vec, dtype=float)
    norms = np.linalg.norm(matrix, axis=1)
    query_norm = float(np.linalg.norm(query_array))
    if query_norm == 0.0:
        return np.zeros(matrix.shape[0], dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        sims = (matrix @ query_array) / (norms * query_norm)
    sims[~np.isfinite(sims)] = 0.0
    return sims


def reciprocal_rank_fusion(rankings: Sequence[Sequence[int]], k: int = 60) -> dict[int, float]:
    """Reciprocal Rank Fusion of several ranked index lists."""
    fused: dict[int, float] = {}
    for ranking in rankings:
        for rank, index in enumerate(ranking, start=1):
            fused[index] = fused.get(index, 0.0) + 1.0 / (k + rank)
    return fused


def hybrid_search(
    engine: Engine,
    workspace: str,
    query: str,
    settings: Settings,
    top_k: int | None = None,
    rerank_top_n: int | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Run hybrid retrieval and return (ranked chunks, diagnostics)."""
    query = (query or "").strip()
    diagnostics: dict[str, Any] = {
        "warnings": [],
        "chunks_searched": 0,
        "bm25_candidates": 0,
        "vector_candidates": 0,
        "best_bm25": 0.0,
        "best_vector": 0.0,
        "relevant": False,
        "rerank_provider": settings.provider_id("rerank"),
        "rerank_used_api": False,
    }
    if not query:
        return [], diagnostics

    missing = settings.missing_settings(("embed",))
    if missing:
        diagnostics["warnings"].append(" ".join(missing))
        return [], diagnostics

    pool_size = max(int(top_k or settings.top_k or 10), int(rerank_top_n or settings.max_contexts or 5) * 2, 5)
    final_n = max(1, int(rerank_top_n or settings.max_contexts or 5))
    signature = settings.embedding_signature

    try:
        rows = store.fetch_chunks(engine, workspace, signature)
    except Exception as exc:  # noqa: BLE001
        diagnostics["warnings"].append(f"Could not read the knowledge base: {exc}")
        return [], diagnostics

    if not rows:
        try:
            other_signatures = store.signature_counts(engine, workspace)
        except Exception:  # noqa: BLE001
            other_signatures = {}
        if any(signature != key for key in other_signatures):
            diagnostics["warnings"].append(
                "Stored documents were indexed with a different embedding model. "
                "Re-index them on the Documents page."
            )
        else:
            diagnostics["warnings"].append("No documents in this workspace yet.")
        return [], diagnostics

    diagnostics["chunks_searched"] = len(rows)

    # --- Keyword (BM25) -----------------------------------------------------
    query_terms = tokenize(query)
    doc_counters: list[Counter[str]] = []
    doc_lengths: list[int] = []
    for row in rows:
        terms = tokenize(str(row.get("text", "")))
        doc_counters.append(Counter(terms))
        doc_lengths.append(len(terms))
    bm25 = bm25_scores(query_terms, doc_counters, doc_lengths)
    bm25_order = [int(i) for i in np.argsort(-bm25) if bm25[i] > 0][:50]

    # --- Semantic (embeddings) ---------------------------------------------
    vector = np.zeros(len(rows), dtype=float)
    try:
        query_vector = providers.embed_texts(settings, [query])[0]
        dims = len(query_vector)
        valid = [i for i, row in enumerate(rows) if len(row.get("embedding") or []) == dims]
        if valid:
            matrix = np.asarray([rows[i]["embedding"] for i in valid], dtype=float)
            vector[valid] = cosine_scores(query_vector, matrix)
        else:
            diagnostics["warnings"].append(
                "Stored embeddings have a different size than the query embedding. "
                "Re-index your documents."
            )
    except Exception as exc:  # noqa: BLE001
        diagnostics["warnings"].append(
            f"Semantic search unavailable: {exc} Keyword search only."
        )
    vector_order = [int(i) for i in np.argsort(-vector) if vector[i] > 0][:50]

    diagnostics["bm25_candidates"] = len(bm25_order)
    diagnostics["vector_candidates"] = len(vector_order)
    best_bm25 = float(np.max(bm25)) if len(bm25) else 0.0
    best_vector = float(np.max(vector)) if len(vector) else 0.0
    diagnostics["best_bm25"] = round(best_bm25, 4)
    diagnostics["best_vector"] = round(best_vector, 4)

    # --- Fusion -------------------------------------------------------------
    fused = reciprocal_rank_fusion([bm25_order, vector_order])
    if not fused:
        diagnostics["warnings"].append("No keyword or semantic match was found for this question.")
        return [], diagnostics
    ordered = sorted(
        fused.keys(),
        key=lambda i: (fused[i], float(vector[i]), float(bm25[i])),
        reverse=True,
    )

    candidates: list[dict[str, Any]] = []
    for index in ordered[:pool_size]:
        row = rows[index]
        candidates.append(
            {
                "chunk_id": int(row["id"]),
                "document_id": int(row["document_id"]),
                "chunk_index": int(row.get("chunk_index", 0)),
                "document": str(row.get("document", "Document")),
                "page": int(row.get("page", 0) or 0),
                "text": str(row.get("text", "")),
                "bm25_score": round(float(bm25[index]), 4),
                "vector_score": round(float(vector[index]), 4),
                "fused_score": round(float(fused[index]), 6),
            }
        )

    # --- Rerank -------------------------------------------------------------
    reranked, warning, used_api = providers.rerank_chunks(
        settings, query, candidates, top_n=final_n
    )
    if warning:
        diagnostics["warnings"].append(warning)
    diagnostics["rerank_used_api"] = bool(used_api)

    if used_api:
        relevant = bool(reranked) and float(reranked[0].get("rerank_score", 0.0)) >= 0.1
    else:
        vec_threshold = 0.08 if settings.provider_id("embed") == "local" else 0.25
        relevant = best_bm25 > 0 or best_vector >= vec_threshold
    diagnostics["relevant"] = bool(relevant and reranked)
    return reranked, diagnostics
