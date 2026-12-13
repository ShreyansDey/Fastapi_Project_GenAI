"""Hybrid retriever orchestrating query embedding, pgvector + FTS, RRF, and neighbors."""

from __future__ import annotations

import uuid
from dataclasses import replace

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database.models.document_chunk import DocumentChunk
from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.queries import (
    fetch_neighbor_chunks,
    fulltext_search,
    semantic_search,
)
from app.retrieval.reranker import rerank_chunks
from app.retrieval.schemas import RetrievedChunk


def embed_query(query: str) -> list[float]:
    """Generate a 768-dim query embedding via local Ollama, falling back to Gemini."""
    url = f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/embeddings"
    try:
        response = httpx.post(
            url,
            json={"model": settings.OLLAMA_EMBEDDING_MODEL, "prompt": query},
            timeout=10.0,
        )
        response.raise_for_status()
        return response.json()["embedding"]
    except httpx.ConnectError:
        from google import genai

        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        res = client.models.embed_content(
            model="gemini-embedding-001",
            contents=query,
            config={"output_dimensionality": settings.OPENAI_EMBEDDING_DIMENSIONS},
        )
        return list(res.embeddings[0].values)  # type: ignore[index,arg-type]


def _resolve_parent_text(session: Session, chunk_id: str | uuid.UUID) -> str | None:
    """Return parent chunk text if `chunk_id` has a `parent_chunk_id`."""
    parent_id = session.scalar(
        select(DocumentChunk.parent_chunk_id).where(DocumentChunk.id == chunk_id)
    )
    if not isinstance(parent_id, (uuid.UUID, str)):
        return None
    parent_text = session.scalar(
        select(DocumentChunk.chunk_text).where(DocumentChunk.id == parent_id)
    )
    return parent_text if isinstance(parent_text, str) else None


def retrieve_passages(
    session: Session,
    query: str,
    ticker: str | None = None,
    fiscal_year: int | None = None,
    limit: int = 10,
    candidate_limit: int = 20,
    include_neighbors: bool = True,
) -> list[RetrievedChunk]:
    """Run hybrid search (pgvector + Postgres FTS), fuse with RRF, and attach neighbors."""
    query_embedding = embed_query(query)

    semantic_hits = semantic_search(
        session,
        query_embedding=query_embedding,
        ticker=ticker,
        fiscal_year=fiscal_year,
        limit=candidate_limit,
    )
    fulltext_hits = fulltext_search(
        session,
        query_text=query,
        ticker=ticker,
        fiscal_year=fiscal_year,
        limit=candidate_limit,
    )

    fused = reciprocal_rank_fusion(semantic_hits, fulltext_hits, limit=candidate_limit)
    reranked = rerank_chunks(query, fused, limit=limit)

    if not include_neighbors:
        return reranked

    return [
        replace(
            chunk,
            chunk_text=_resolve_parent_text(session, chunk.id) or chunk.chunk_text,
            neighbors=fetch_neighbor_chunks(
                session,
                document_id=chunk.document_id,
                chunk_index=chunk.chunk_index,
            ),
        )
        for chunk in reranked
    ]
