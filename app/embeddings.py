"""Offline hashing embedder used when no embedding API is configured.

It is a deterministic bag-of-words / bigram hashing embedder. It is not as
strong as a neural embedding model, but it lets the app run fully offline and
gives a working semantic-ish signal for small document sets.
"""

from __future__ import annotations

import hashlib
import math
import re
from collections import Counter

import numpy as np

EMBED_DIM = 768
_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _tokens(text: str) -> list[str]:
    return _TOKEN_RE.findall((text or "").lower())


def local_embed_one(text: str, dim: int = EMBED_DIM) -> list[float]:
    tokens = _tokens(text)
    features: Counter[str] = Counter()
    for token in tokens:
        features[token] += 1.0
    for left, right in zip(tokens, tokens[1:]):
        features[f"{left} {right}"] += 0.5

    vector = np.zeros(dim, dtype=np.float64)
    for feature, weight in features.items():
        digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
        value = int.from_bytes(digest, "big")
        index = value % dim
        sign = 1.0 if (value >> 63) & 1 else -1.0
        vector[index] += sign * (1.0 + math.log(weight))

    norm = float(np.linalg.norm(vector))
    if norm == 0.0:
        return [0.0] * dim
    return (vector / norm).tolist()


def local_embed(texts: list[str]) -> list[list[float]]:
    return [local_embed_one(text) for text in texts]
