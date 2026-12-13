"""Re-embed all document_chunks in Supabase using Gemini gemini-embedding-001 (768 dims).

Run from backend/:
    uv run python -m scripts.reembed_gemini
"""

from __future__ import annotations

import argparse
import time

from google import genai
from google.genai.errors import ClientError
from sqlalchemy import create_engine, select, update
from sqlalchemy.orm import Session

from app.config import settings
from app.database.models.document_chunk import DocumentChunk

BATCH_SIZE = 50


def main() -> None:
    if not settings.GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is not set in backend/.env")

    client = genai.Client(api_key=settings.GEMINI_API_KEY)
    engine = create_engine(settings.DATABASE_URL)

    with Session(engine) as session:
        ids = list(
            session.execute(select(DocumentChunk.id).order_by(DocumentChunk.id))
            .scalars()
            .all()
        )
        total = len(ids)
        print(f"Re-embedding {total} chunks with gemini-embedding-001 (768 dims)...")

        parser = argparse.ArgumentParser()
        parser.add_argument("--start", type=int, default=0)
        args = parser.parse_args()

        for i in range(args.start, total, BATCH_SIZE):
            batch_ids = ids[i : i + BATCH_SIZE]
            rows = session.execute(
                select(DocumentChunk.id, DocumentChunk.chunk_text).where(
                    DocumentChunk.id.in_(batch_ids)
                )
            ).all()
            texts = [row[1] for row in rows]
            while True:
                try:
                    res = client.models.embed_content(
                        model="gemini-embedding-001",
                        contents=texts,
                        config={"output_dimensionality": settings.OPENAI_EMBEDDING_DIMENSIONS},
                    )
                    break
                except ClientError as exc:
                    if "429" in str(exc) or "RESOURCE_EXHAUSTED" in str(exc):
                        print("Rate limited (429), sleeping 30s...")
                        time.sleep(30)
                    else:
                        raise
            for row, emb in zip(rows, res.embeddings, strict=True):  # type: ignore[arg-type]
                session.execute(
                    update(DocumentChunk)
                    .where(DocumentChunk.id == row[0])
                    .values(embedding=list(emb.values))  # type: ignore[arg-type]
                )
            session.commit()
            print(f"Updated {min(i + BATCH_SIZE, total)}/{total}")

    print("Done! All chunks now use Gemini 768-dim embeddings.")


if __name__ == "__main__":
    main()
