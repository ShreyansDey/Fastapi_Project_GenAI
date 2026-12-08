"""Ingestion package for parsing, chunking, and embedding SEC 10-K filings."""

from app.ingestion.chunker import ChunkPayload, chunk_markdown_file
from app.ingestion.embeddings import EmbeddingProvider, embed_texts

__all__ = ["ChunkPayload", "EmbeddingProvider", "chunk_markdown_file", "embed_texts"]
