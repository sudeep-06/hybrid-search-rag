"""PDF parsing and chunking."""

from __future__ import annotations

import io
import re
from dataclasses import dataclass

from pypdf import PdfReader


class IngestError(Exception):
    """Raised when a document cannot be read or has no usable text."""


@dataclass
class Chunk:
    index: int
    page: int
    text: str


_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")
_HSPACE = re.compile(r"[ \t]+")


def clean_text(text: str) -> str:
    text = (text or "").replace("\x00", " ")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _HSPACE.sub(" ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def chunk_text(text: str, max_chars: int = 1800, overlap: int = 200) -> list[str]:
    """Split text into overlapping chunks of at most about max_chars characters."""
    text = (text or "").strip()
    if not text:
        return []
    if max_chars <= 0:
        raise ValueError("max_chars must be positive")
    overlap = max(0, min(overlap, max_chars - 1))

    units = [unit.strip() for unit in _SENTENCE_SPLIT.split(text) if unit and unit.strip()]

    # Break very long units (tables, OCR runs) into readable pieces.
    pieces: list[str] = []
    step = max(1, max_chars - overlap)
    for unit in units:
        if len(unit) <= max_chars:
            pieces.append(unit)
            continue
        start = 0
        while len(unit) - start > max_chars:
            pieces.append(unit[start : start + max_chars].strip())
            start += step
        rest = unit[start:].strip()
        if rest:
            pieces.append(rest)

    chunks: list[str] = []
    current = ""
    for piece in pieces:
        if not current:
            current = piece
            continue
        candidate = f"{current} {piece}"
        if len(candidate) <= max_chars:
            current = candidate
            continue
        chunks.append(current)
        if overlap > 0:
            tail = current[-overlap:]
            space = tail.find(" ")
            if 0 <= space < len(tail) - 1:
                tail = tail[space + 1 :]
            current = f"{tail} {piece}".strip()
            if len(current) > max_chars:
                chunks.append(current[:max_chars].strip())
                current = current[max_chars:].strip()
        else:
            current = piece

    if current.strip():
        chunks.append(current.strip())
    return [chunk for chunk in chunks if chunk]


def extract_pdf(data: bytes, filename: str = "") -> list[tuple[int, str]]:
    """Return a list of (page_number, text) with non-empty pages only."""
    try:
        reader = PdfReader(io.BytesIO(data))
    except Exception as exc:  # noqa: BLE001 - library raises many types
        raise IngestError(f"Could not read the PDF: {exc}") from exc

    if getattr(reader, "is_encrypted", False):
        try:
            result = reader.decrypt("")
        except Exception as exc:  # noqa: BLE001
            raise IngestError("This PDF is password protected.") from exc
        if not result:
            raise IngestError("This PDF is password protected.")

    pages: list[tuple[int, str]] = []
    for page_number, page in enumerate(reader.pages, start=1):
        try:
            raw = page.extract_text() or ""
        except Exception:  # noqa: BLE001 - skip unreadable pages
            raw = ""
        text = clean_text(raw)
        if text:
            pages.append((page_number, text))

    if not pages:
        name = f" ({filename})" if filename else ""
        raise IngestError(
            f"No selectable text found{name}. Scanned PDFs need OCR before upload."
        )
    return pages


def chunk_pages(
    pages: list[tuple[int, str]], max_chars: int = 1800, overlap: int = 200
) -> list[Chunk]:
    chunks: list[Chunk] = []
    index = 0
    for page_number, text in pages:
        for piece in chunk_text(text, max_chars=max_chars, overlap=overlap):
            chunks.append(Chunk(index=index, page=page_number, text=piece))
            index += 1
    return chunks
