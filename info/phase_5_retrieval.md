# Phase 5 — Hybrid Retrieval (`pgvector` + Postgres FTS + RRF)

## 1. What Is Phase 5? (Layman Explanation)

Imagine you have 25 huge SEC 10-K filings (hundreds of pages each) stored in **Supabase** (which is hosted PostgreSQL). When a user asks:
> *"How did Apple's services revenue perform?"*

We can't send all 25 books to the AI—it's too slow and expensive. Instead, **Phase 5 is our search engine**. It finds the **top 5–10 most relevant paragraphs** using **two** search methods at the same time:

1. **Semantic Search (`pgvector`):** Searches by **meaning**. Even if the filing says *"App Store and cloud sales"* instead of *"services revenue"*, `pgvector` finds it.
2. **Full-Text Search (Postgres FTS):** Searches by **exact words** (like `Ctrl+F`, replacing BM25 from the video). Great for exact numbers, product names, or `"Item 7"`.
3. **Reciprocal Rank Fusion (RRF):** Combines both ranked lists into one master ranking—paragraphs that appear in **both** lists shoot to the top.
4. **Neighbor Chunks:** Grabs the paragraph right before (`-1`) and right after (`+1`) each hit so sentences or tables aren't cut in half.

---

## 2. Visual Flow

```mermaid
flowchart LR
    Q["User Query"] --> EMB["Ollama: nomic-embed-text (768 dims)"]
    Q --> FTS["Postgres FTS (search_vector)"]
    EMB --> VEC["pgvector Cosine Search (<=>)"]
    VEC --> RRF["Reciprocal Rank Fusion (RRF)"]
    FTS --> RRF
    RRF --> NBR["Fetch Neighbor Chunks (-1, +1)"]
    NBR --> OUT["Ranked RetrievedChunk List"]
```

---

## 3. Complete Code & Line-by-Line Explanation

### A. `backend/app/retrieval/schemas.py`
Defines the immutable data container for every retrieved chunk.

```python
"""Schemas for hybrid retrieval results."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class RetrievedChunk:
    """A single document chunk returned by semantic, full-text, or fused search."""

    id: uuid.UUID
    document_id: uuid.UUID
    chunk_index: int
    chunk_text: str
    score: float
    metadata: dict[str, Any] = field(default_factory=dict)
    neighbors: list[str] = field(default_factory=list)
```

---

### B. `backend/app/retrieval/queries.py`
Runs the SQL queries against `document_chunks` in Supabase:
- `_apply_metadata_filters`: Filters by `ticker` and `fiscal_year` in JSONB `metadata`.
- `semantic_search`: Uses `pgvector` cosine distance (`<=>`), converting distance to similarity (`1.0 - distance`).
- `fulltext_search`: Uses Postgres `websearch_to_tsquery('english', ...)` and `ts_rank(...)` against `search_vector`.
- `fetch_neighbor_chunks`: Fetches `chunk_index - 1` and `chunk_index + 1` for the same `document_id`.

```python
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
```

---

### C. `backend/app/retrieval/fusion.py`
Merges both ranked lists using **Reciprocal Rank Fusion (RRF)**: `score += 1.0 / (k + rank)`.

```python
"""Reciprocal Rank Fusion (RRF) for merging ranked retrieval lists."""

from __future__ import annotations

import uuid
from dataclasses import replace

from app.retrieval.schemas import RetrievedChunk


def reciprocal_rank_fusion(
    *result_lists: list[RetrievedChunk],
    k: int = 60,
    limit: int = 10,
) -> list[RetrievedChunk]:
    """Merge multiple ranked chunk lists using Reciprocal Rank Fusion.

    Each chunk's score is accumulated as `1 / (k + rank)` (1-indexed) across
    all lists in which it appears.
    """
    scores: dict[uuid.UUID, float] = {}
    chunks_by_id: dict[uuid.UUID, RetrievedChunk] = {}

    for results in result_lists:
        for rank, chunk in enumerate(results, start=1):
            scores[chunk.id] = scores.get(chunk.id, 0.0) + 1.0 / (k + rank)
            if chunk.id not in chunks_by_id:
                chunks_by_id[chunk.id] = chunk

    ranked_ids = sorted(scores, key=lambda cid: scores[cid], reverse=True)[:limit]
    return [replace(chunks_by_id[cid], score=scores[cid]) for cid in ranked_ids]
```

---

### D. `backend/app/retrieval/retriever.py`
Orchestrates embedding (via local Ollama `nomic-embed-text`), both searches, RRF fusion, and neighbor attachment.

```python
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

    fused = reciprocal_rank_fusion(semantic_hits, fulltext_hits, limit=limit)

    if not include_neighbors:
        return fused

    return [
        replace(
            chunk,
            neighbors=fetch_neighbor_chunks(
                session,
                document_id=chunk.document_id,
                chunk_index=chunk.chunk_index,
            ),
        )
        for chunk in fused
    ]
```

---

## 4. How We Verified It
- **Unit tests:** `pytest tests/test_retrieval_unit.py -v` (3 passed — mocked DB & Ollama).
- **Integration test:** `pytest -m integration tests/test_retrieval_integration.py -v` (1 passed against live Supabase).
- **Smoke script:** `python -m scripts.smoke_retrieval` (printed top Apple, NVIDIA, Microsoft 10-K hits).
