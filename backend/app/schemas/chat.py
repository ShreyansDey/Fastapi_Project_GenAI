"""Pydantic schemas for chat threads, messages, and streaming requests.

Layman summary:
    Defines the exact shape of data sent between the React frontend and the
    FastAPI backend when creating conversations, loading history, or
    streaming a new message.

Technical details:
    Uses Pydantic v2 `BaseModel` with `ConfigDict(from_attributes=True)` so
    SQLAlchemy ORM models serialize cleanly into JSON responses.
"""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ThreadCreate(BaseModel):
    """Request body for creating a new chat thread."""

    title: str = Field(default="New Chat", min_length=1, max_length=255)


class ThreadUpdate(BaseModel):
    """Request body for renaming an existing chat thread."""

    title: str = Field(min_length=1, max_length=255)


class ThreadResponse(BaseModel):
    """Serialized chat thread returned to the frontend."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    created_at: datetime
    updated_at: datetime


class CitationResponse(BaseModel):
    """Serialized citation attached to an assistant message."""

    id: UUID
    chunk_id: UUID
    quote: str | None = None
    chunk_text: str | None = None
    ticker: str | None = None
    fiscal_year: int | None = None
    filing_type: str | None = None
    section: str | None = None
    page_number: int | None = None


class ChatMessageResponse(BaseModel):
    """Serialized chat message returned when loading thread history."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    thread_id: UUID
    role: str
    content: str
    created_at: datetime
    citations: list[CitationResponse] = Field(default_factory=list)


class ChatStreamRequest(BaseModel):
    """Request payload for `POST /chat/stream` compatible with Vercel AI SDK."""

    thread_id: UUID
    messages: list[dict[str, Any]]
    filters: dict[str, Any] | None = None
