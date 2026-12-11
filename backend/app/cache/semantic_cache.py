"""In-memory + pgvector-compatible semantic query cache."""

from __future__ import annotations

import math
from dataclasses import dataclass

from app.agent.schemas import GroundedAnswer
from app.retrieval.retriever import embed_query


@dataclass(frozen=True)
class CacheEntry:
    query_embedding: list[float]
    answer: GroundedAnswer


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


class SemanticQueryCache:
    """Caches grounded answers keyed by query embedding similarity."""

    def __init__(self, threshold: float = 0.95, max_entries: int = 200) -> None:
        self.threshold = threshold
        self.max_entries = max_entries
        self._entries: list[CacheEntry] = []

    def get(self, query: str) -> GroundedAnswer | None:
        if not self._entries:
            return None
        q_emb = embed_query(query)
        best_score = 0.0
        best_answer: GroundedAnswer | None = None
        for entry in self._entries:
            score = _cosine_similarity(q_emb, entry.query_embedding)
            if score >= self.threshold and score > best_score:
                best_score = score
                best_answer = entry.answer
        return best_answer

    def set(self, query: str, answer: GroundedAnswer) -> None:
        if answer.insufficient_evidence:
            return
        q_emb = embed_query(query)
        if len(self._entries) >= self.max_entries:
            self._entries.pop(0)
        self._entries.append(CacheEntry(query_embedding=q_emb, answer=answer))


query_cache = SemanticQueryCache()
