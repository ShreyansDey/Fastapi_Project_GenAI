"""Pydantic AI tools wrapping Phase 5 hybrid retrieval."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field

from pydantic_ai import RunContext
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent.schemas import SourcePassage
from app.database.models.document_chunk import DocumentChunk
from app.retrieval.queries import fetch_neighbor_chunks
from app.retrieval.retriever import retrieve_passages


@dataclass
class AgentDeps:
    """Runtime dependencies injected into the Pydantic AI agent."""

    session: Session
    retrieved_chunk_ids: set[uuid.UUID] = field(default_factory=set)


def search_filings(
    ctx: RunContext[AgentDeps],
    query: str,
    ticker: str | None = None,
    fiscal_year: int | None = None,
    limit: int = 5,
) -> list[SourcePassage]:
    """Search SEC 10-K filings using hybrid semantic + full-text retrieval."""
    chunks = retrieve_passages(
        ctx.deps.session,
        query=query,
        ticker=ticker,
        fiscal_year=fiscal_year,
        limit=limit,
        include_neighbors=True,
    )
    passages: list[SourcePassage] = []
    for c in chunks:
        ctx.deps.retrieved_chunk_ids.add(c.id)
        meta = c.metadata or {}
        passages.append(
            SourcePassage(
                chunk_id=c.id,
                document_id=c.document_id,
                chunk_index=c.chunk_index,
                chunk_text=c.chunk_text,
                ticker=meta.get("ticker"),
                fiscal_year=meta.get("fiscal_year"),
                filing_type=meta.get("filing_type"),
                section=meta.get("section"),
                page_number=meta.get("page_number"),
                neighbors=c.neighbors,
            )
        )
    return passages


def read_chunk(
    ctx: RunContext[AgentDeps],
    chunk_id: uuid.UUID,
) -> SourcePassage | None:
    """Read a specific chunk by its UUID."""
    stmt = select(DocumentChunk).where(DocumentChunk.id == chunk_id)
    chunk = ctx.deps.session.execute(stmt).scalar_one_or_none()
    if chunk is None:
        return None
    ctx.deps.retrieved_chunk_ids.add(chunk.id)
    meta = chunk.chunk_metadata or {}
    return SourcePassage(
        chunk_id=chunk.id,
        document_id=chunk.document_id,
        chunk_index=chunk.chunk_index,
        chunk_text=chunk.chunk_text,
        ticker=meta.get("ticker"),
        fiscal_year=meta.get("fiscal_year"),
        filing_type=meta.get("filing_type"),
        section=meta.get("section"),
        page_number=meta.get("page_number"),
    )


def read_surrounding_chunks(
    ctx: RunContext[AgentDeps],
    document_id: uuid.UUID,
    chunk_index: int,
    window: int = 1,
) -> list[str]:
    """Read neighboring chunks before and after `chunk_index` for full context."""
    return fetch_neighbor_chunks(
        ctx.deps.session,
        document_id=document_id,
        chunk_index=chunk_index,
        window=window,
    )
