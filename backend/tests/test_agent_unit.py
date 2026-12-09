"""Unit tests for Phase 5B grounded agent validator and schemas."""

from __future__ import annotations

import uuid

from app.agent.schemas import Citation, GroundedAnswer
from app.agent.validator import (
    INSUFFICIENT_EVIDENCE_MESSAGE,
    validate_grounded_answer,
)


def _make_citation(chunk_id: uuid.UUID) -> Citation:
    return Citation(
        chunk_id=chunk_id,
        ticker="AAPL",
        fiscal_year=2024,
        filing_type="10-K",
        section="Item 7",
        page_number=32,
        quote="Services net sales increased 13%.",
    )


def test_validator_keeps_valid_citations_and_strips_hallucinated() -> None:
    valid_id = uuid.uuid4()
    fake_id = uuid.uuid4()
    answer = GroundedAnswer(
        answer="Apple Services revenue grew 13%.",
        citations=[_make_citation(valid_id), _make_citation(fake_id)],
        insufficient_evidence=False,
    )

    validated = validate_grounded_answer(answer, retrieved_chunk_ids={valid_id})

    assert validated.insufficient_evidence is False
    assert len(validated.citations) == 1
    assert validated.citations[0].chunk_id == valid_id


def test_validator_triggers_fallback_when_no_valid_citations() -> None:
    fake_id = uuid.uuid4()
    answer = GroundedAnswer(
        answer="Made up answer.",
        citations=[_make_citation(fake_id)],
        insufficient_evidence=False,
    )

    validated = validate_grounded_answer(answer, retrieved_chunk_ids=set())

    assert validated.insufficient_evidence is True
    assert validated.citations == []
    assert validated.answer == INSUFFICIENT_EVIDENCE_MESSAGE
