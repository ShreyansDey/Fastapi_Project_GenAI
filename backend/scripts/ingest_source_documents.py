"""Ingest converted SEC 10-K Markdown filings into the `source_documents` table.

Layman summary:
    Reads all 25 Markdown 10-K files from `data/markdown/` using
    `manifest.json` and saves each one as a row in the Supabase Postgres
    `source_documents` table so we can chunk and search them later.

Technical details:
    Uses `async_session_factory` from `app.database.session` to upsert/insert
    `SourceDocument` records keyed by unique `accession_number`. Skips
    filings already present in the database unless `--overwrite` is passed.

Usage:
    uv run --project backend python backend/scripts/ingest_source_documents.py
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from datetime import date
from pathlib import Path

from sqlalchemy import select

from app.database.models.source_document import SourceDocument
from app.database.session import async_session_factory

REPO_ROOT = Path(__file__).resolve().parents[2]
MARKDOWN_DIR = REPO_ROOT / "data" / "markdown"
MANIFEST_PATH = MARKDOWN_DIR / "manifest.json"

COMPANY_NAMES: dict[str, str] = {
    "AAPL": "Apple Inc.",
    "AMZN": "Amazon.com, Inc.",
    "GOOGL": "Alphabet Inc.",
    "MSFT": "Microsoft Corporation",
    "NVDA": "NVIDIA Corporation",
}


async def ingest_source_documents(overwrite: bool = False) -> None:
    """Load `data/markdown/manifest.json` and insert each filing into `source_documents`.

    Layman:
        Loops through every filing in `manifest.json`, reads its Markdown text,
        and saves it into the database.

    Technical:
        Queries `SourceDocument` by `accession_number` to ensure idempotency.
        Extracts `fiscal_year` from the parent folder name in `local_path`
        (e.g. `2025/...` -> `2025`) and commits all changes in a single
        async transaction.
    """
    if not MANIFEST_PATH.exists():
        raise FileNotFoundError(f"Manifest not found: {MANIFEST_PATH}")

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    filings = manifest.get("filings", [])
    print(f"Found {len(filings)} filing(s) in {MANIFEST_PATH}")

    inserted = 0
    updated = 0
    skipped = 0

    async with async_session_factory() as db:
        for entry in filings:
            accession = entry["accession_number"]
            local_rel = Path(entry["local_path"].replace("\\", "/"))
            md_path = MARKDOWN_DIR / local_rel

            if not md_path.exists():
                print(f"[MISSING] {md_path} does not exist, skipping.")
                skipped += 1
                continue

            content_md = md_path.read_text(encoding="utf-8")
            fiscal_year = int(local_rel.parts[0]) if local_rel.parts[0].isdigit() else int(entry["filing_date"][:4])
            ticker = entry["ticker"].upper()
            company_name = COMPANY_NAMES.get(ticker, ticker)
            filing_date = date.fromisoformat(entry["filing_date"])

            result = await db.execute(
                select(SourceDocument).where(SourceDocument.accession_number == accession)
            )
            existing = result.scalar_one_or_none()

            if existing is not None:
                if not overwrite:
                    print(f"[SKIP] {ticker} {fiscal_year} ({accession}) already in DB")
                    skipped += 1
                    continue
                existing.ticker = ticker
                existing.company_name = company_name
                existing.filing_type = entry["form"]
                existing.fiscal_year = fiscal_year
                existing.filing_date = filing_date
                existing.source_url = entry.get("source_url")
                existing.content_markdown = content_md
                updated += 1
                print(f"[UPDATE] {ticker} {fiscal_year} ({accession})")
            else:
                doc = SourceDocument(
                    ticker=ticker,
                    company_name=company_name,
                    filing_type=entry["form"],
                    fiscal_year=fiscal_year,
                    filing_date=filing_date,
                    accession_number=accession,
                    source_url=entry.get("source_url"),
                    content_markdown=content_md,
                )
                db.add(doc)
                inserted += 1
                print(f"[INSERT] {ticker} {fiscal_year} ({accession})")

        await db.commit()

    print(f"\nDone! Inserted: {inserted}, Updated: {updated}, Skipped: {skipped}")


def main() -> None:
    """Parse CLI arguments and run the async `source_documents` ingestion."""
    parser = argparse.ArgumentParser(description="Ingest Markdown 10-K filings into source_documents.")
    parser.add_argument("--overwrite", action="store_true", help="Update existing rows in DB.")
    args = parser.parse_args()
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(ingest_source_documents(overwrite=args.overwrite))


if __name__ == "__main__":
    main()
