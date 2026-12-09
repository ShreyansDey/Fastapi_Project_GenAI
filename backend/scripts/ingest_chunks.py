"""Chunk local Markdown 10-K filings, generate OpenAI embeddings, and store in `document_chunks`.

Layman summary:
    Takes each 10-K filing from `data/markdown/`, chops it into smart index
    cards with Docling's HierarchicalChunker, asks OpenAI for each card's
    1,536-number "meaning fingerprint", and saves both the fingerprint and
    a keyword search index into Supabase Postgres.

Technical details:
    Queries `SourceDocument` rows from Postgres, resolves local `.md` paths
    via `data/markdown/manifest.json`, runs `chunk_markdown_file()`, batches
    texts to `AsyncOpenAI.embeddings.create(model=settings.OPENAI_EMBEDDING_MODEL)`,
    and inserts `DocumentChunk` rows with `embedding` (`vector(1536)`) and
    `search_vector` (`func.to_tsvector("english", content)`).

Usage:
    # 1-chunk smoke test:
    uv run python -m scripts.ingest_chunks --ticker AAPL --year 2025 --limit-docs 1 --limit-chunks 1

    # Full corpus ingestion:
    uv run python -m scripts.ingest_chunks
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

from sqlalchemy import delete, func, select, text

from app.database.models.document_chunk import DocumentChunk
from app.database.models.source_document import SourceDocument
from app.database.session import async_session_factory
from app.ingestion.chunker import chunk_markdown_file
from app.ingestion.embeddings import EmbeddingProvider, embed_texts

REPO_ROOT = Path(__file__).resolve().parents[2]
MARKDOWN_DIR = REPO_ROOT / "data" / "markdown"
MANIFEST_PATH = MARKDOWN_DIR / "manifest.json"


def _load_manifest_paths() -> dict[str, Path]:
    """Map `accession_number` -> local `.md` `Path` from `data/markdown/manifest.json`."""
    if not MANIFEST_PATH.exists():
        raise FileNotFoundError(f"Manifest not found: {MANIFEST_PATH}")
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    mapping: dict[str, Path] = {}
    for entry in manifest.get("filings", []):
        rel = Path(entry["local_path"].replace("\\", "/"))
        mapping[entry["accession_number"]] = MARKDOWN_DIR / rel
    return mapping


async def ingest_chunks(
    *,
    provider: EmbeddingProvider = "gemini",
    ticker: str | None = None,
    year: int | None = None,
    limit_docs: int | None = None,
    limit_chunks: int | None = None,
    batch_size: int = 50,
    overwrite: bool = False,
) -> None:
    """Chunk matching `SourceDocument` filings, embed them, and insert into `document_chunks`.

    Layman:
        Finds the requested filings, skips any that are already chunked
        (unless `--overwrite` is used), creates their chunks + embeddings
        using your chosen provider (`gemini`, `openai`, or `ollama`), and
        saves them to Supabase.

    Technical:
        Filters `SourceDocument` by `ticker`/`year`/`limit_docs`, checks
        existing `DocumentChunk` counts for idempotency, invokes
        `chunk_markdown_file`, embeds via `embed_texts(provider=provider)`,
        and bulk-adds `DocumentChunk` rows with `to_tsvector('english', content)`.
    """
    manifest_paths = _load_manifest_paths()

    async with async_session_factory() as db:
        await db.execute(text("SET statement_timeout = 0"))
        stmt = select(SourceDocument).order_by(
            SourceDocument.ticker.asc(), SourceDocument.fiscal_year.desc()
        )
        if ticker:
            stmt = stmt.where(SourceDocument.ticker == ticker.upper())
        if year:
            stmt = stmt.where(SourceDocument.fiscal_year == year)
        if limit_docs:
            stmt = stmt.limit(limit_docs)

        docs = list((await db.execute(stmt)).scalars().all())
        if not docs:
            print("No matching source_documents found.")
            return

        print(f"Processing {len(docs)} source document(s)...")

        for doc in docs:
            existing_count = await db.scalar(
                select(func.count(DocumentChunk.id)).where(DocumentChunk.document_id == doc.id)
            )
            if existing_count and not overwrite:
                print(f"[SKIP] {doc.ticker} {doc.fiscal_year} already has {existing_count} chunks.")
                continue

            if existing_count and overwrite:
                await db.execute(
                    delete(DocumentChunk).where(DocumentChunk.document_id == doc.id)
                )
                await db.commit()
                print(f"[CLEAN] Deleted {existing_count} existing chunks for {doc.ticker} {doc.fiscal_year}")

            md_path = manifest_paths.get(doc.accession_number)
            if not md_path or not md_path.exists():
                print(f"[MISSING] Markdown file not found for {doc.ticker} {doc.fiscal_year} ({doc.accession_number})")
                continue

            print(f"[CHUNKING] {doc.ticker} {doc.fiscal_year} ({md_path.name}) ...")
            chunks = chunk_markdown_file(
                md_path,
                ticker=doc.ticker,
                company_name=doc.company_name,
                filing_type=doc.filing_type,
                fiscal_year=doc.fiscal_year,
            )

            if limit_chunks is not None:
                chunks = chunks[:limit_chunks]

            if not chunks:
                print(f"[WARN] No chunks produced for {doc.ticker} {doc.fiscal_year}")
                continue

            print(f"[EMBEDDING] {len(chunks)} chunk(s) with provider={provider} ...")
            vectors = await embed_texts(
                [c.content for c in chunks],
                provider=provider,
                batch_size=batch_size,
            )

            # Use a fresh DB session for inserting so idle connections don't drop during long embeddings
            async with async_session_factory() as insert_db:
                await insert_db.execute(text("SET statement_timeout = 0"))
                for i, (chunk, vector) in enumerate(zip(chunks, vectors, strict=True), start=1):
                    meta = dict(chunk.metadata)
                    if chunk.section:
                        meta["section"] = chunk.section
                    insert_db.add(
                        DocumentChunk(
                            document_id=doc.id,
                            chunk_index=chunk.chunk_index,
                            chunk_text=chunk.content,
                            token_count=max(1, len(chunk.content) // 4),
                            chunk_metadata=meta,
                            embedding=vector,
                            search_vector=func.to_tsvector("english", chunk.content),
                        )
                    )
                    if i % 25 == 0:
                        await insert_db.commit()

                await insert_db.commit()
            print(f"[OK] Saved {len(chunks)} chunk(s) for {doc.ticker} {doc.fiscal_year}")


def main() -> None:
    """Parse CLI arguments and run the async chunk ingestion pipeline."""
    parser = argparse.ArgumentParser(description="Chunk and embed SEC 10-K Markdown filings.")
    parser.add_argument(
        "--provider",
        type=str,
        choices=["gemini", "openai", "ollama"],
        default="gemini",
        help="Embedding provider to use (default: gemini)",
    )
    parser.add_argument("--ticker", type=str, default=None, help="Filter by ticker (e.g. AAPL)")
    parser.add_argument("--year", type=int, default=None, help="Filter by fiscal year (e.g. 2025)")
    parser.add_argument("--limit-docs", type=int, default=None, help="Max number of filings to process")
    parser.add_argument("--limit-chunks", type=int, default=None, help="Max chunks per filing (for testing)")
    parser.add_argument("--batch-size", type=int, default=50, help="Embedding batch size")
    parser.add_argument("--overwrite", action="store_true", help="Re-chunk and overwrite existing chunks")
    args = parser.parse_args()

    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    asyncio.run(
        ingest_chunks(
            provider=args.provider,
            ticker=args.ticker,
            year=args.year,
            limit_docs=args.limit_docs,
            limit_chunks=args.limit_chunks,
            batch_size=args.batch_size,
            overwrite=args.overwrite,
        )
    )


if __name__ == "__main__":
    main()
