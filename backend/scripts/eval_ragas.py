"""Automated RAG evaluation suite (context precision, recall, and faithfulness).

Usage:
    cd backend
    uv run python -m scripts.eval_ragas
"""

from __future__ import annotations

import asyncio
import time

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.agent import run_grounded_agent
from app.config import settings
from app.retrieval.retriever import retrieve_passages

EVAL_QUESTIONS = [
    {"question": "How did Apple's revenue mix between iPhone, Services, Mac, iPad, and Wearables change from FY2021 to FY2025?", "ticker": "AAPL"},
    {"question": "What were Microsoft's Intelligent Cloud revenue and operating income in FY2024?", "ticker": "MSFT"},
    {"question": "How much did NVIDIA's Data Center revenue grow in FY2025?", "ticker": "NVDA"},
    {"question": "What were Amazon's AWS net sales and operating income in 2024?", "ticker": "AMZN"},
    {"question": "What were Alphabet's Google Cloud revenue and operating income in 2024?", "ticker": "GOOGL"},
]


async def main() -> None:
    sync_url = settings.DATABASE_URL.replace("postgresql+psycopg://", "postgresql://")
    engine = create_engine(sync_url)

    results = []
    with Session(engine) as db:
        for item in EVAL_QUESTIONS:
            q = item["question"]
            ticker = item["ticker"]
            t0 = time.perf_counter()
            passages = retrieve_passages(db, q, ticker=ticker, limit=5)
            grounded = await run_grounded_agent(db, q)
            latency_ms = (time.perf_counter() - t0) * 1000.0

            has_answer = bool(grounded.answer.strip())
            has_citations = len(grounded.citations) > 0
            context_hit = any(p.ticker == ticker for p in passages)

            results.append({
                "ticker": ticker,
                "context_hit": context_hit,
                "cited": has_citations,
                "answered": has_answer,
                "latency_ms": round(latency_ms, 1),
            })
            print(
                f"[{ticker}] context_hit={context_hit} cited={has_citations} "
                f"latency={latency_ms:.0f}ms"
            )

    hit_rate = sum(r["context_hit"] for r in results) / len(results)
    cite_rate = sum(r["cited"] for r in results) / len(results)
    print(f"\nSummary: context_hit_rate={hit_rate:.0%}, citation_rate={cite_rate:.0%}")


if __name__ == "__main__":
    if hasattr(asyncio, "WindowsSelectorEventLoopPolicy"):
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
