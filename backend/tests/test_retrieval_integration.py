"""Integration tests for hybrid retrieval against the ingested Supabase corpus."""

from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.config import settings
from app.retrieval.retriever import retrieve_passages


@pytest.mark.integration
def test_retrieve_passages_against_corpus() -> None:
    engine = create_engine(settings.DATABASE_URL)
    with Session(engine) as session:
        results = retrieve_passages(
            session,
            query="Apple services revenue",
            ticker="AAPL",
            limit=5,
        )

    assert len(results) > 0
    assert any("services" in r.chunk_text.lower() for r in results)
