"""Docling HierarchicalChunker wrapper for SEC 10-K Markdown filings.

Layman summary:
    Reads a 10-K Markdown file, breaks it into bite-sized "index cards"
    along natural headings, paragraphs, and tables, and labels each card
    with its section name, company ticker, and year.

Technical details:
    Uses `DocumentConverter(allowed_formats=[InputFormat.MD])` to parse
    Markdown into a `DoclingDocument`, then runs `HierarchicalChunker` from
    `docling.chunking`. Contextualizes each chunk with its heading hierarchy
    and splits any oversized chunk (>24,000 chars) on line boundaries to
    stay safely under `text-embedding-3-small`'s 8,191-token limit.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from docling.chunking import HierarchicalChunker
from docling.datamodel.base_models import InputFormat
from docling.document_converter import DocumentConverter

# ~6,000 tokens max per chunk to stay safely below OpenAI's 8,191-token limit
MAX_CHUNK_CHARS = 24_000


@dataclass(slots=True)
class ChunkPayload:
    """Structured representation of a single document chunk ready for embedding."""

    chunk_index: int
    content: str
    section: str | None
    metadata: dict[str, Any]


def _split_oversized_text(text: str, max_chars: int = MAX_CHUNK_CHARS) -> list[str]:
    """Split an oversized text block on line boundaries without exceeding `max_chars`.

    Layman:
        If a single financial table is too huge for OpenAI to read at once,
        this cuts it into smaller pieces at line breaks.

    Technical:
        Accumulates lines into buffers up to `max_chars`. Falls back to hard
        character slicing only if a single line itself exceeds `max_chars`.
    """
    if len(text) <= max_chars:
        return [text]

    parts: list[str] = []
    current_lines: list[str] = []
    current_len = 0

    for line in text.splitlines(keepends=True):
        if len(line) > max_chars:
            if current_lines:
                parts.append("".join(current_lines).strip())
                current_lines = []
                current_len = 0
            for i in range(0, len(line), max_chars):
                parts.append(line[i : i + max_chars].strip())
            continue

        if current_len + len(line) > max_chars and current_lines:
            parts.append("".join(current_lines).strip())
            current_lines = [line]
            current_len = len(line)
        else:
            current_lines.append(line)
            current_len += len(line)

    if current_lines:
        parts.append("".join(current_lines).strip())

    return [p for p in parts if p]


def chunk_markdown_file(
    md_path: Path,
    *,
    ticker: str,
    company_name: str,
    filing_type: str,
    fiscal_year: int,
    max_chunk_chars: int = MAX_CHUNK_CHARS,
) -> list[ChunkPayload]:
    """Parse a Markdown file with Docling and return hierarchical `ChunkPayload` items.

    Layman:
        Opens a Markdown 10-K file, chops it into labeled index cards using
        Docling's hierarchical chunker, and returns the list of cards.

    Technical:
        Converts `md_path` using `DocumentConverter(allowed_formats=[InputFormat.MD])`,
        iterates `HierarchicalChunker().chunk(dl_doc)`, extracts `chunk.meta.headings`,
        contextualizes text via `chunker.contextualize(chunk)`, and applies
        `_split_oversized_text` if needed.
    """
    converter = DocumentConverter(allowed_formats=[InputFormat.MD])
    conv_result = converter.convert(md_path)
    dl_doc = conv_result.document

    chunker = HierarchicalChunker()
    raw_chunks = chunker.chunk(dl_doc=dl_doc)

    payloads: list[ChunkPayload] = []
    idx = 0

    for chunk in raw_chunks:
        headings: list[str] = list(chunk.meta.headings) if chunk.meta and chunk.meta.headings else []
        section = " > ".join(headings)[:255] if headings else None
        text = chunker.contextualize(chunk=chunk).strip()
        if not text:
            continue

        for sub_text in _split_oversized_text(text, max_chars=max_chunk_chars):
            payloads.append(
                ChunkPayload(
                    chunk_index=idx,
                    content=sub_text,
                    section=section,
                    metadata={
                        "ticker": ticker,
                        "company_name": company_name,
                        "filing_type": filing_type,
                        "fiscal_year": fiscal_year,
                        "headings": headings,
                    },
                )
            )
            idx += 1

    return payloads
