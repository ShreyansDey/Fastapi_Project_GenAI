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
