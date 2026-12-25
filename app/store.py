"""SQL storage for documents and chunk embeddings (SQLite or PostgreSQL)."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from functools import lru_cache
from typing import Any, Sequence

from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    create_engine,
    delete,
    func,
    select,
    update,
)
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.pool import StaticPool

metadata = MetaData()

documents = Table(
    "documents",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("workspace", String(128), nullable=False, index=True),
    Column("name", String(512), nullable=False),
    Column("size", Integer, nullable=False, default=0),
    Column("pages", Integer, nullable=False, default=0),
    Column("chunk_count", Integer, nullable=False, default=0),
    Column("embedding_signature", String(256), nullable=False),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    ),
)

chunks = Table(
    "chunks",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column(
        "document_id",
        Integer,
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("workspace", String(128), nullable=False, index=True),
    Column("chunk_index", Integer, nullable=False),
    Column("page", Integer, nullable=False),
    Column("text", Text, nullable=False),
    Column("embedding", JSON, nullable=False),
    Column("embedding_signature", String(256), nullable=False, index=True),
)


@lru_cache(maxsize=8)
def get_engine(db_url: str) -> Engine:
    """Create (and cache) an engine, and make sure the tables exist."""
    url = (db_url or "").strip()
    if not url:
        raise ValueError("Database URL is required.")
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://") :]

    parsed = make_url(url)
    kwargs: dict[str, Any] = {"pool_pre_ping": True}
    if parsed.get_backend_name() == "sqlite":
        if parsed.database and parsed.database != ":memory:":
            parent = os.path.dirname(os.path.abspath(parsed.database))
            if parent:
                os.makedirs(parent, exist_ok=True)
        kwargs["connect_args"] = {"check_same_thread": False}
        if not parsed.database or parsed.database == ":memory:":
            kwargs["poolclass"] = StaticPool

    engine = create_engine(url, **kwargs)
    metadata.create_all(engine)
    return engine


def add_document(
    engine: Engine,
    workspace: str,
    name: str,
    pages: int,
    chunks_list: Sequence[Any],
    vectors: Sequence[Sequence[float]],
    signature: str,
    size: int = 0,
) -> int:
    """Store a document, its chunks and their embeddings. Returns the doc id."""
    if len(chunks_list) != len(vectors):
        raise ValueError("Each chunk must have exactly one embedding vector.")
    with engine.begin() as conn:
        result = conn.execute(
            documents.insert().values(
                workspace=workspace,
                name=name,
                size=int(size),
                pages=int(pages),
                chunk_count=len(chunks_list),
                embedding_signature=signature,
            )
        )
        doc_id = int(result.inserted_primary_key[0])
        rows = [
            {
                "document_id": doc_id,
                "workspace": workspace,
                "chunk_index": int(chunk.index),
                "page": int(chunk.page),
                "text": chunk.text,
                "embedding": [float(x) for x in vector],
                "embedding_signature": signature,
            }
            for chunk, vector in zip(chunks_list, vectors)
        ]
        if rows:
            conn.execute(chunks.insert(), rows)
    return doc_id


def list_documents(engine: Engine, workspace: str) -> list[dict[str, Any]]:
    stmt = (
        select(documents)
        .where(documents.c.workspace == workspace)
        .order_by(documents.c.created_at.desc(), documents.c.id.desc())
    )
    with engine.connect() as conn:
        rows = conn.execute(stmt).mappings().all()
    return [dict(row) for row in rows]


def delete_document(engine: Engine, workspace: str, doc_id: int) -> bool:
    with engine.begin() as conn:
        conn.execute(
            delete(chunks).where(
                chunks.c.document_id == doc_id, chunks.c.workspace == workspace
            )
        )
        result = conn.execute(
            delete(documents).where(
                documents.c.id == doc_id, documents.c.workspace == workspace
            )
        )
        return result.rowcount > 0


def delete_all_documents(engine: Engine, workspace: str) -> int:
    with engine.begin() as conn:
        conn.execute(delete(chunks).where(chunks.c.workspace == workspace))
        result = conn.execute(delete(documents).where(documents.c.workspace == workspace))
        return int(result.rowcount or 0)


def fetch_chunks(
    engine: Engine, workspace: str, signature: str | None = None
) -> list[dict[str, Any]]:
    stmt = (
        select(
            chunks.c.id,
            chunks.c.document_id,
            chunks.c.chunk_index,
            chunks.c.page,
            chunks.c.text,
            chunks.c.embedding,
            chunks.c.embedding_signature,
            documents.c.name.label("document"),
        )
        .select_from(chunks.join(documents, chunks.c.document_id == documents.c.id))
        .where(chunks.c.workspace == workspace)
    )
    if signature is not None:
        stmt = stmt.where(chunks.c.embedding_signature == signature)
    stmt = stmt.order_by(chunks.c.id)
    with engine.connect() as conn:
        rows = conn.execute(stmt).mappings().all()
    return [dict(row) for row in rows]


def signature_counts(engine: Engine, workspace: str) -> dict[str, int]:
    stmt = (
        select(documents.c.embedding_signature, func.count(documents.c.id))
        .where(documents.c.workspace == workspace)
        .group_by(documents.c.embedding_signature)
    )
    with engine.connect() as conn:
        rows = conn.execute(stmt).all()
    return {str(sig): int(count) for sig, count in rows}


def documents_needing_reindex(
    engine: Engine, workspace: str, signature: str
) -> list[dict[str, Any]]:
    return [
        doc
        for doc in list_documents(engine, workspace)
        if doc.get("embedding_signature") != signature
    ]


def update_document_embeddings(
    engine: Engine,
    workspace: str,
    doc_id: int,
    vectors: Sequence[Sequence[float]],
    signature: str,
) -> bool:
    """Replace the embeddings of one document (used after changing embedder)."""
    with engine.begin() as conn:
        rows = conn.execute(
            select(chunks.c.id)
            .where(chunks.c.document_id == doc_id, chunks.c.workspace == workspace)
            .order_by(chunks.c.chunk_index, chunks.c.id)
        ).all()
        if len(rows) != len(vectors):
            raise ValueError("Vector count does not match the stored chunks.")
        for (chunk_id,), vector in zip(rows, vectors):
            conn.execute(
                update(chunks)
                .where(chunks.c.id == int(chunk_id))
                .values(
                    embedding=[float(x) for x in vector],
                    embedding_signature=signature,
                )
            )
        result = conn.execute(
            update(documents)
            .where(documents.c.id == doc_id, documents.c.workspace == workspace)
            .values(embedding_signature=signature)
        )
        return result.rowcount > 0


def document_chunks(
    engine: Engine, workspace: str, doc_id: int
) -> list[dict[str, Any]]:
    stmt = (
        select(chunks.c.id, chunks.c.chunk_index, chunks.c.page, chunks.c.text)
        .where(chunks.c.document_id == doc_id, chunks.c.workspace == workspace)
        .order_by(chunks.c.chunk_index, chunks.c.id)
    )
    with engine.connect() as conn:
        rows = conn.execute(stmt).mappings().all()
    return [dict(row) for row in rows]
