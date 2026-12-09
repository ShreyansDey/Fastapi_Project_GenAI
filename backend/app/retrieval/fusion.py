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
