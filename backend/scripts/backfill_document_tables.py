"""Backfill `document_tables` from `data/markdown/` filings without re-embedding.

Usage:
    cd backend
    uv run python -m scripts.backfill_document_tables
"""

from __future__ import annotations

import asyncio
import json
import uuid
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.database.models import DocumentTable, SourceDocument
from app.database.session import async_session_factory
from app.ingestion.tables import extract_markdown_tables


async def main() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    markdown_dir = repo_root / "data" / "markdown"
    manifest_path = markdown_dir / "manifest.json"
    if not manifest_path.exists():
        print(f"Manifest not found at {manifest_path}")
        return

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    filings = manifest.get("filings", [])

    total_inserted = 0
    async with async_session_factory() as db:
        for filing in filings:
            ticker = filing.get("ticker")
            filing_date = filing.get("filing_date", "")
            local_path = filing.get("local_path", "").replace("\\", "/")
            if not ticker or not filing_date or not local_path:
                continue

            fiscal_year = int(filing_date[:4])
            md_file = markdown_dir / local_path
            if not md_file.exists():
                print(f"Skipping missing file: {md_file}")
                continue

            doc_id = await db.scalar(
                select(SourceDocument.id).where(
                    SourceDocument.ticker == ticker,
                    SourceDocument.fiscal_year == fiscal_year,
                )
            )
            if not doc_id:
                print(f"No SourceDocument found for {ticker} {fiscal_year}")
                continue

            text = md_file.read_text(encoding="utf-8", errors="ignore")
            extracted = extract_markdown_tables(text)
            if not extracted:
                continue

            rows = [
                {
                    "id": uuid.uuid4(),
                    "document_id": doc_id,
                    "table_index": tbl.table_index,
                    "title": tbl.title,
                    "units": tbl.units,
                    "markdown": tbl.markdown,
                    "table_data": tbl.table_data,
                }
                for tbl in extracted
            ]
            stmt = (
                pg_insert(DocumentTable)
                .values(rows)
                .on_conflict_do_nothing(index_elements=["document_id", "table_index"])
            )
            result = await db.execute(stmt)
            inserted = result.rowcount or 0
            total_inserted += inserted
            print(f"{ticker} {fiscal_year}: extracted {len(extracted)} tables, inserted {inserted}")

        await db.commit()
    print(f"Backfill complete. Total inserted: {total_inserted} rows into document_tables.")


if __name__ == "__main__":
    if hasattr(asyncio, "WindowsSelectorEventLoopPolicy"):
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
