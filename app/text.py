"""Shared text tokenization helpers."""

from __future__ import annotations

import re

_TOKEN_RE = re.compile(r"[a-z0-9]+")

STOPWORDS = frozenset(
    """
    a an and are as at be been being but by can could did do does doing for from
    had has have having he her here hers him his how i if in into is it its
    itself just me my no nor not of off on once only or other our ours out over
    own same she should so some such than that the their theirs them then there
    these they this those through to too under until up very was we were what
    when where which while who whom why will with would you your yours
    about above after again against all am any because before below between
    both during each few further more most myself ourselves ourselves
    themselves yourself yourselves
    """.split()
)


def tokenize(text: str) -> list[str]:
    """Lowercase word tokens without stopwords or single characters."""
    return [
        token
        for token in _TOKEN_RE.findall((text or "").lower())
        if len(token) > 1 and token not in STOPWORDS
    ]
