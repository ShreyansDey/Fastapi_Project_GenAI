"""Hybrid retrieval package (pgvector + Postgres FTS + RRF)."""

from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.retriever import embed_query, retrieve_passages
from app.retrieval.schemas import RetrievedChunk

__all__ = [
    "RetrievedChunk",
    "embed_query",
    "reciprocal_rank_fusion",
    "retrieve_passages",
]
