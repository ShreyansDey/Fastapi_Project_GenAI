"""PDF & transcript parser for Indian financial reports (INR Crores/Lakhs)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import fitz  # PyMuPDF


@dataclass(frozen=True)
class ParsedPage:
    """Extracted text and detected currency scale for a single PDF page."""

    page_number: int
    text: str
    detected_scale: str | None = None


def detect_currency_scale(text: str) -> str | None:
    """Detect whether a financial statement page reports in Crores or Lakhs."""
    lowered = text.lower()
    if re.search(r"\b(crore|crores|cr\.?)\b", lowered):
        return "crores"
    if re.search(r"\b(lakh|lakhs)\b", lowered):
        return "lakhs"
    return None


def parse_pdf_pages(pdf_path: Path) -> list[ParsedPage]:
    """Extract cleaned text per page from a PDF file using PyMuPDF."""
    pages: list[ParsedPage] = []
    with fitz.open(pdf_path) as doc:
        for idx, page in enumerate(doc, start=1):
            raw_text = page.get_text("text").strip()
            if not raw_text:
                continue
            pages.append(
                ParsedPage(
                    page_number=idx,
                    text=raw_text,
                    detected_scale=detect_currency_scale(raw_text),
                )
            )
    return pages


def chunk_pages(
    pages: list[ParsedPage],
    *,
    chunk_size: int = 1200,
    overlap: int = 200,
) -> list[dict[str, object]]:
    """Split parsed PDF pages into overlapping text chunks with page metadata."""
    chunks: list[dict[str, object]] = []
    chunk_idx = 0
    for page in pages:
        text = page.text
        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            piece = text[start:end].strip()
            if piece:
                chunks.append(
                    {
                        "chunk_index": chunk_idx,
                        "chunk_text": piece,
                        "page_number": page.page_number,
                        "detected_scale": page.detected_scale,
                    }
                )
                chunk_idx += 1
            if end == len(text):
                break
            start = max(0, end - overlap)
    return chunks
