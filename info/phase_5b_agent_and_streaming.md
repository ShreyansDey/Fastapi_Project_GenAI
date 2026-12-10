# Phase 5B — Grounded AI Agent & Streaming (Pydantic AI)

## 1. What Is Phase 5B? (Layman Explanation)

In Phase 5, we built the **search engine**. In **Phase 5B**, we connect that search engine to an **AI Analyst** (**Pydantic AI + Gemini 2.5 Flash**) that:
1. Reads the user's question and calls `search_filings` to get real SEC 10-K paragraphs.
2. Writes an answer **strictly** from those paragraphs (no guessing, no investment advice).
3. Attaches exact **Citations** (`chunk_id`, `ticker`, `fiscal_year`, `quote`).
4. Passes through a **Grounding Validator** (a "bouncer" that strips any fake/hallucinated `chunk_id`s).
5. Streams the answer word-by-word to the frontend via `POST /chat/stream` and saves the message + citations to Supabase.

---

## 2. Visual Flow

```mermaid
flowchart TD
    Q["User Question -> POST /chat/stream"] --> AG["Pydantic AI Agent (Gemini 3.5 Flash Lite)"]
    AG -->|Tool: search_filings| SEARCH["semantic_search + fulltext_search"]
    SEARCH --> RRF["reciprocal_rank_fusion"]
    RRF --> NBR["fetch_neighbor_chunks (-1, +1)"]
    DB[("Supabase: document_chunks")] --> SEARCH
    NBR --> DEPS["AgentDeps.retrieved_chunk_ids"]
    AG -->|Structured Output| GA["GroundedAnswer"]
    GA --> VAL["validate_grounded_answer"]
    DEPS --> VAL
    VAL -->|ok| STREAM["Stream 0:'token' + Save MessageCitation"]
    VAL -->|fail / empty| FALLBACK["insufficient_evidence = True"]
```

---

## 3. Complete Code & Explanation

### A. `backend/app/agent/schemas.py`
Forces the LLM to return structured JSON (`GroundedAnswer`) instead of free-form text.

```python
"""Pydantic schemas for grounded agent responses and citations."""

from __future__ import annotations

import uuid

from pydantic import BaseModel, Field


class Citation(BaseModel):
    """A single verifiable citation pointing to a retrieved filing chunk."""

    chunk_id: uuid.UUID
    ticker: str | None = None
    fiscal_year: int | None = None
    filing_type: str | None = None
    section: str | None = None
    page_number: int | None = None
    quote: str = Field(
        ..., description="Short verbatim excerpt from the chunk supporting the claim."
    )


class SourcePassage(BaseModel):
    """A retrieved passage formatted for agent inspection."""

    chunk_id: uuid.UUID
    document_id: uuid.UUID
    chunk_index: int
    chunk_text: str
    ticker: str | None = None
    fiscal_year: int | None = None
    filing_type: str | None = None
    section: str | None = None
    page_number: int | None = None
    neighbors: list[str] = Field(default_factory=list)


class GroundedAnswer(BaseModel):
    """Structured output returned by the grounded SEC filing agent."""

    answer: str = Field(
        ..., description="Clear, factual answer grounded strictly in retrieved filings."
    )
    citations: list[Citation] = Field(default_factory=list)
    insufficient_evidence: bool = Field(
        default=False,
        description="True when the retrieved filings do not contain enough evidence.",
    )
```

---

### B. `backend/app/agent/prompts.py`

```python
"""System prompts enforcing strict grounding in SEC filings."""

SYSTEM_PROMPT = """You are a financial document analyst assistant.
Your job is to answer questions strictly using the SEC 10-K filings retrieved via your tools.

Rules you MUST follow:
1. Always call `search_filings` before answering any factual question about a company.
2. Answer ONLY using facts explicitly present in the retrieved passages. Do NOT extrapolate, guess, or use outside knowledge.
3. Never provide investment advice, buy/sell recommendations, or forward-looking speculation.
4. Every factual claim must be backed by a `Citation` with the exact `chunk_id` from the tool output and a short verbatim `quote`.
5. If the retrieved passages do not contain enough evidence to answer the question (for example, asking whether GenAI improved margins when no filing states that), set `insufficient_evidence=True` and clearly state what is missing.
"""
```

---

### C. `backend/app/agent/tools.py`
Wraps Phase 5 retrieval as Pydantic AI tools and records every `chunk_id` seen in `ctx.deps.retrieved_chunk_ids`.

```python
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
```

---

### D. `backend/app/agent/validator.py`

```python
"""Grounding validator ensuring every citation matches a genuinely retrieved chunk."""

from __future__ import annotations

import uuid

from app.agent.schemas import GroundedAnswer

INSUFFICIENT_EVIDENCE_MESSAGE = (
    "I could not find enough evidence in the ingested SEC filings to answer that "
    "question reliably."
)


def validate_grounded_answer(
    answer: GroundedAnswer,
    retrieved_chunk_ids: set[uuid.UUID],
) -> GroundedAnswer:
    """Filter out unverified citations and enforce controlled fallback if needed."""
    valid_citations = [
        c for c in answer.citations if c.chunk_id in retrieved_chunk_ids
    ]

    if answer.insufficient_evidence:
        return GroundedAnswer(
            answer=answer.answer or INSUFFICIENT_EVIDENCE_MESSAGE,
            citations=valid_citations,
            insufficient_evidence=True,
        )

    if not valid_citations:
        return GroundedAnswer(
            answer=INSUFFICIENT_EVIDENCE_MESSAGE,
            citations=[],
            insufficient_evidence=True,
        )

    return GroundedAnswer(
        answer=answer.answer,
        citations=valid_citations,
        insufficient_evidence=False,
    )
```

---

### E. `backend/app/agent/agent.py`

```python
"""Pydantic AI agent for grounded SEC filing Q&A."""

from __future__ import annotations

from pydantic_ai import Agent
from pydantic_ai.models.google import GoogleModel
from pydantic_ai.providers.google import GoogleProvider
from sqlalchemy.orm import Session

from app.agent.prompts import SYSTEM_PROMPT
from app.agent.schemas import GroundedAnswer
from app.agent.tools import (
    AgentDeps,
    read_chunk,
    read_surrounding_chunks,
    search_filings,
)
from app.agent.validator import validate_grounded_answer
from app.config import settings

grounded_agent = Agent(
    GoogleModel(
        "gemini-2.5-flash",
        provider=GoogleProvider(api_key=settings.GEMINI_API_KEY or "missing-key"),
    ),
    deps_type=AgentDeps,
    output_type=GroundedAnswer,
    system_prompt=SYSTEM_PROMPT,
    tools=[search_filings, read_chunk, read_surrounding_chunks],
)


async def run_grounded_agent(
    session: Session,
    user_query: str,
) -> GroundedAnswer:
    """Run the grounded agent and validate its citations."""
    deps = AgentDeps(session=session)
    result = await grounded_agent.run(user_query, deps=deps)
    return validate_grounded_answer(result.output, deps.retrieved_chunk_ids)
```

---

## 4. How We Verified It
- **Unit tests:** `pytest tests/test_agent_unit.py -v` (2 passed — verifies valid citations are kept, hallucinated `chunk_id`s are stripped, and `insufficient_evidence` fallback triggers when no valid citations exist).
