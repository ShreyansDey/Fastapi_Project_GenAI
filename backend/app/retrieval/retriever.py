"""Hybrid retriever orchestrating query embedding, pgvector + FTS, RRF, and neighbors."""

from __future__ import annotations

from dataclasses import replace

import httpx
from sqlalchemy.orm import Session

from app.config import settings
from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.queries import (
    fetch_neighbor_chunks,
    fulltext_search,
    semantic_search,
)
from app.retrieval.reranker import rerank_chunks
from app.retrieval.schemas import RetrievedChunk


def embed_query(query: str) -> list[float]:
    """Generate a query embedding using the configured Ollama embedding model."""
    url = f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/embeddings"
    response = httpx.post(
        url,
        json={"model": settings.OLLAMA_EMBEDDING_MODEL, "prompt": query},
        timeout=30.0,
    )
    response.raise_for_status()
    return response.json()["embedding"]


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
            neighbors=fetch_neighbor_chunks(
                session,
                document_id=chunk.document_id,
                chunk_index=chunk.chunk_index,
            ),
        )
        for chunk in reranked
    ]
