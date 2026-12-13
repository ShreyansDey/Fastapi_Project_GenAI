"""Lightweight Langfuse HTTP tracer (no-op when keys are unset)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

import httpx
import structlog

from app.config import settings

logger = structlog.get_logger(__name__)


async def trace_chat_turn(
    *,
    thread_id: str,
    user_id: str,
    question: str,
    answer: str,
    latency_ms: float,
    citations_count: int,
    metadata: dict[str, Any] | None = None,
) -> None:
    """Send a trace event to Langfuse if `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` are set."""
    if not settings.LANGFUSE_PUBLIC_KEY or not settings.LANGFUSE_SECRET_KEY:
        return

    now = datetime.now(UTC).isoformat()
    trace_id = str(uuid.uuid4())
    payload = {
        "batch": [
            {
                "id": str(uuid.uuid4()),
                "type": "trace-create",
                "timestamp": now,
                "body": {
                    "id": trace_id,
                    "name": "chat_turn",
                    "userId": user_id,
                    "sessionId": thread_id,
                    "input": {"question": question},
                    "output": {"answer": answer, "citations_count": citations_count},
                    "metadata": {
                        "latency_ms": round(latency_ms, 2),
                        **(metadata or {}),
                    },
                },
            }
        ]
    }

    url = f"{settings.LANGFUSE_HOST.rstrip('/')}/api/public/ingestion"
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(
                url,
                json=payload,
                auth=(settings.LANGFUSE_PUBLIC_KEY, settings.LANGFUSE_SECRET_KEY),
            )
            resp.raise_for_status()
    except httpx.HTTPError:
        logger.warning("langfuse_trace_failed", trace_id=trace_id)
