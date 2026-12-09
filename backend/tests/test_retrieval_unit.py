"""Unit tests for hybrid retrieval (RRF fusion and retriever orchestration)."""

from __future__ import annotations

import uuid
from unittest.mock import MagicMock, patch

from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.retriever import retrieve_passages
from app.retrieval.schemas import RetrievedChunk


def _make_chunk(idx: int, score: float = 0.0) -> RetrievedChunk:
    return RetrievedChunk(
        id=uuid.UUID(int=idx),
        document_id=uuid.UUID(int=100),
        chunk_index=idx,
        chunk_text=f"Chunk text {idx}",
        score=score,
        metadata={"ticker": "AAPL", "fiscal_year": 2024},
    )


def test_rrf_prioritizes_chunks_appearing_in_both_lists() -> None:
    c1, c2, c3 = _make_chunk(1), _make_chunk(2), _make_chunk(3)
    # c2 appears in both lists, c1 only in semantic (rank 1), c3 only in FTS (rank 1)
    semantic = [c1, c2]
    fulltext = [c3, c2]

    fused = reciprocal_rank_fusion(semantic, fulltext, k=60, limit=10)

    assert fused[0].id == c2.id
    assert len(fused) == 3
    assert fused[0].score > fused[1].score


def test_rrf_respects_limit_and_handles_empty_lists() -> None:
    c1, c2, c3 = _make_chunk(1), _make_chunk(2), _make_chunk(3)

    assert reciprocal_rank_fusion([], [], limit=5) == []

    fused = reciprocal_rank_fusion([c1, c2, c3], [], limit=2)
    assert [c.id for c in fused] == [c1.id, c2.id]


def test_retrieve_passages_orchestrates_search_fusion_and_neighbors() -> None:
    c1 = _make_chunk(1, score=0.9)
    c2 = _make_chunk(2, score=0.8)
    mock_session = MagicMock()

    with (
        patch("app.retrieval.retriever.embed_query", return_value=[0.1] * 768) as mock_embed,
        patch("app.retrieval.retriever.semantic_search", return_value=[c1]) as mock_sem,
        patch("app.retrieval.retriever.fulltext_search", return_value=[c2, c1]) as mock_fts,
        patch(
            "app.retrieval.retriever.fetch_neighbor_chunks",
            return_value=["prev", "next"],
        ) as mock_neighbors,
    ):
        results = retrieve_passages(
            mock_session,
            query="Apple services revenue",
            ticker="AAPL",
            fiscal_year=2024,
            limit=5,
            include_neighbors=True,
        )

    mock_embed.assert_called_once_with("Apple services revenue")
    mock_sem.assert_called_once()
    mock_fts.assert_called_once()
    assert results[0].id == c1.id
    assert results[0].neighbors == ["prev", "next"]
    assert mock_neighbors.call_count == 2
