"""Smoke-test script to print top hybrid retrieval hits for client-brief queries."""

from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.config import settings
from app.retrieval import retrieve_passages

SMOKE_QUERIES: list[tuple[str, str | None]] = [
    (
        "Across Apple's 10-Ks, how did the revenue mix between iPhone, Services, Mac, iPad, and Wearables change?",
        "AAPL",
    ),
    (
        "How did NVIDIA describe demand drivers and customer concentration for its Data Center business?",
        "NVDA",
    ),
    (
        "What changed in the way Microsoft describes Azure, AI infrastructure, and cloud capacity constraints?",
        "MSFT",
    ),
]


def main() -> None:
    engine = create_engine(settings.DATABASE_URL)
    with Session(engine) as session:
        for query, ticker in SMOKE_QUERIES:
            print("\n" + "=" * 80)
            print(f"Query: {query}")
            print(f"Filter: ticker={ticker}")
            passages = retrieve_passages(session, query=query, ticker=ticker, limit=3)
            for i, p in enumerate(passages, start=1):
                print(
                    f"\n[{i}] score={p.score:.4f} | chunk_index={p.chunk_index} "
                    f"| meta={p.metadata}"
                )
                print(p.chunk_text[:300].replace("\n", " ") + "...")


if __name__ == "__main__":
    main()
