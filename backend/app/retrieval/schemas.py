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
