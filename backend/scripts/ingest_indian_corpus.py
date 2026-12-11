"""Ingest Indian corporate PDFs & transcripts from data/indian_corpus/manifest_india.json.

Run from backend/:
    uv run python -m scripts.ingest_indian_corpus
"""

from __future__ import annotations

import json
import uuid
from pathlib import Path

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.database.models.document_chunk import DocumentChunk
from app.database.models.source_document import SourceDocument
from app.ingestion.indian_pdf import chunk_pages, parse_pdf_pages
from app.retrieval.retriever import embed_query

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
MANIFEST_PATH = DATA_DIR / "indian_corpus" / "manifest_india.json"


def ingest_manifest() -> None:
    if not MANIFEST_PATH.exists():
        print(f"Manifest not found: {MANIFEST_PATH}")
        return

    entries = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    engine = create_engine(settings.DATABASE_URL)

    with Session(engine) as session:
        for entry in entries:
            pdf_path = DATA_DIR / entry["file_path"]
            if not pdf_path.exists():
                print(f"Skipping missing file: {pdf_path}")
                continue

            existing = session.execute(
                select(SourceDocument).where(
                    SourceDocument.ticker == entry["ticker"],
                    SourceDocument.fiscal_year == entry["fiscal_year"],
                    SourceDocument.filing_type == entry["filing_type"],
                )
            ).scalar_one_or_none()
            if existing is not None:
                print(f"Already ingested: {entry['ticker']} {entry['fiscal_year']}")
                continue

            doc = SourceDocument(
                id=uuid.uuid4(),
                ticker=entry["ticker"],
                company_name=entry["company_name"],
                filing_type=entry["filing_type"],
                fiscal_year=entry["fiscal_year"],
                source_path=str(pdf_path),
            )
            session.add(doc)
            session.flush()

            pages = parse_pdf_pages(pdf_path)
            chunks = chunk_pages(pages)
            print(f"Ingesting {entry['ticker']} ({len(chunks)} chunks)...")

            for c in chunks:
                text = str(c["chunk_text"])
                embedding = embed_query(text)
                meta = {
                    "ticker": entry["ticker"],
                    "company_name": entry["company_name"],
                    "market": entry.get("market", "India"),
                    "filing_type": entry["filing_type"],
                    "fiscal_year": entry["fiscal_year"],
                    "currency": entry.get("currency", "INR"),
                    "scale": c["detected_scale"] or entry.get("scale", "crores"),
                    "page_number": c["page_number"],
                }
                session.add(
                    DocumentChunk(
                        document_id=doc.id,
                        chunk_index=int(c["chunk_index"]),  # type: ignore[arg-type]
                        chunk_text=text,
                        embedding=embedding,
                        search_vector=func.to_tsvector("english", text),
                        token_count=len(text.split()),
                        chunk_metadata=meta,
                    )
                )

            session.commit()
            print(f"Done: {entry['ticker']} {entry['fiscal_year']}")


if __name__ == "__main__":
    ingest_manifest()
