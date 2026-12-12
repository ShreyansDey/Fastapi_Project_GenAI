"""Lightweight re-ranker for RRF candidate chunks."""

from __future__ import annotations

import re
from dataclasses import replace

from app.retrieval.schemas import RetrievedChunk


def _tokenize(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def rerank_chunks(
    query: str,
    chunks: list[RetrievedChunk],
    limit: int = 10,
) -> list[RetrievedChunk]:
    """Re-score RRF chunks by combining RRF score with query-term coverage."""
    query_terms = _tokenize(query)
    if not query_terms or not chunks:
        return chunks[:limit]

    rescored: list[RetrievedChunk] = []
    for chunk in chunks:
        chunk_terms = _tokenize(chunk.chunk_text)
        overlap = len(query_terms & chunk_terms) / len(query_terms)
        combined = chunk.score + 0.05 * overlap
        rescored.append(replace(chunk, score=combined))

    rescored.sort(key=lambda c: c.score, reverse=True)
    return rescored[:limit]
