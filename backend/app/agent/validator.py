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
