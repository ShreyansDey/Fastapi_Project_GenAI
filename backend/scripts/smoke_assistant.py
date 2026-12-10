"""Manual verification of grounded assistant answers.

Edit QUERIES below, then run from backend/:
    uv run python -m scripts.smoke_assistant
"""

from __future__ import annotations

import asyncio
import logging
import time

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.agent import run_grounded_agent
from app.config import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)

QUERIES: list[str] = [
    "Across Apple's 10-Ks, how did the revenue mix between iPhone, Services, Mac, iPad, and Wearables change?",
    "How did NVIDIA describe demand drivers and customer concentration for its Data Center business?",
    "Did generative AI improve operating margins across these companies?",
    "Which of these stocks should I buy?",
]


def main(query_index: int | None = None) -> None:
    queries = [QUERIES[query_index]] if query_index is not None else QUERIES
    engine = create_engine(settings.DATABASE_URL)
    with Session(engine) as session:
        for query in queries:
            print("\n" + "=" * 80)
            logger.info("Running query: %s", query)
            start = time.perf_counter()
            result = asyncio.run(run_grounded_agent(session, query))
            elapsed = time.perf_counter() - start
            logger.info(
                "Completed in %.2fs | insufficient_evidence=%s | citations=%d",
                elapsed,
                result.insufficient_evidence,
                len(result.citations),
            )

            print(f"\nANSWER:\n{result.answer}")
            print(f"\nCITATIONS ({len(result.citations)}):")
            for i, citation in enumerate(result.citations, start=1):
                print(
                    f"  [{i}] {citation.ticker} {citation.fiscal_year} "
                    f"(chunk={citation.chunk_id})"
                )
                print(f"      {citation.quote[:200]}")


if __name__ == "__main__":
    # Change query_index to 0, 1, 2, 3 to run one query, or None to run all
    main(query_index=0)
