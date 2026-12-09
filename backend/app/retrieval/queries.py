"""Database queries for pgvector semantic search, Postgres FTS, and neighbor chunks."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.database.models.document_chunk import DocumentChunk
from app.retrieval.schemas import RetrievedChunk


def _apply_metadata_filters(
    stmt: Select[Any],
    ticker: str | None = None,
    fiscal_year: int | None = None,
) -> Select[Any]:
    """Apply optional ticker and fiscal_year filters against chunk JSONB metadata."""
    if ticker is not None:
        stmt = stmt.where(DocumentChunk.chunk_metadata["ticker"].astext == ticker.upper())
    if fiscal_year is not None:
        stmt = stmt.where(
            DocumentChunk.chunk_metadata["fiscal_year"].astext == str(fiscal_year)
        )
    return stmt


def semantic_search(
    session: Session,
    query_embedding: list[float],
    ticker: str | None = None,
    fiscal_year: int | None = None,
    limit: int = 10,
) -> list[RetrievedChunk]:
    """Return top chunks ordered by pgvector cosine similarity."""
    distance = DocumentChunk.embedding.cosine_distance(query_embedding)
    stmt = (
        select(DocumentChunk, (1.0 - distance).label("score"))
        .order_by(distance.asc())
        .limit(limit)
    )
    stmt = _apply_metadata_filters(stmt, ticker=ticker, fiscal_year=fiscal_year)

    rows = session.execute(stmt).all()
    return [
        RetrievedChunk(
            id=row[0].id,
            document_id=row[0].document_id,
            chunk_index=row[0].chunk_index,
            chunk_text=row[0].chunk_text,
            score=float(row[1]),
            metadata=row[0].chunk_metadata or {},
        )
        for row in rows
    ]


def fulltext_search(
    session: Session,
    query_text: str,
    ticker: str | None = None,
    fiscal_year: int | None = None,
    limit: int = 10,
) -> list[RetrievedChunk]:
    """Return top chunks ordered by Postgres full-text search rank."""
    ts_query = func.websearch_to_tsquery("english", query_text)
    rank = func.ts_rank(DocumentChunk.search_vector, ts_query)
    stmt = (
        select(DocumentChunk, rank.label("score"))
        .where(DocumentChunk.search_vector.op("@@")(ts_query))
        .order_by(rank.desc())
        .limit(limit)
    )
    stmt = _apply_metadata_filters(stmt, ticker=ticker, fiscal_year=fiscal_year)

    rows = session.execute(stmt).all()
    return [
        RetrievedChunk(
            id=row[0].id,
            document_id=row[0].document_id,
            chunk_index=row[0].chunk_index,
            chunk_text=row[0].chunk_text,
            score=float(row[1]),
            metadata=row[0].chunk_metadata or {},
        )
        for row in rows
    ]


def fetch_neighbor_chunks(
    session: Session,
    document_id: uuid.UUID,
    chunk_index: int,
    window: int = 1,
) -> list[str]:
    """Fetch adjacent chunk texts around `chunk_index` for surrounding context."""
    stmt = (
        select(DocumentChunk.chunk_text)
        .where(
            DocumentChunk.document_id == document_id,
            DocumentChunk.chunk_index >= chunk_index - window,
            DocumentChunk.chunk_index <= chunk_index + window,
            DocumentChunk.chunk_index != chunk_index,
        )
        .order_by(DocumentChunk.chunk_index.asc())
    )
    return list(session.execute(stmt).scalars().all())
