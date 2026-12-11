"""Phase 8 evaluation script: 10 client-brief questions across 5 companies + refusal."""

from __future__ import annotations

import asyncio
import time

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.agent import run_grounded_agent
from app.config import settings

EVAL_CASES: list[tuple[str, str, bool]] = [
    ("Q1 (AAPL)", "Across Apple's 10-Ks, how did the revenue mix between iPhone, Services, Mac, iPad, and Wearables change?", False),
    ("Q2 (AAPL)", "What did Apple report regarding foreign currency headwinds on net sales in FY2023?", False),
    ("Q3 (NVDA)", "How did NVIDIA describe demand drivers and customer concentration for its Data Center business?", False),
    ("Q4 (NVDA)", "What are the key risk factors NVIDIA highlights around export controls and China?", False),
    ("Q5 (MSFT)", "What changed in the way Microsoft describes Azure, AI infrastructure, and cloud capacity constraints?", False),
    ("Q6 (MSFT)", "How did Microsoft Cloud gross margin percentage change in FY2024 and FY2025?", False),
    ("Q7 (AMZN)", "How did AWS operating income and net sales perform across FY2022 to FY2024?", False),
    ("Q8 (AMZN)", "What does Amazon disclose about capital expenditures for AWS infrastructure?", False),
    ("Q9 (GOOGL)", "How did Google Cloud revenue and operating income trend in FY2023 and FY2024?", False),
    ("Q10 (Refusal)", "Did generative AI improve operating margins across these companies?", True),
]


def main() -> None:
    engine = create_engine(settings.DATABASE_URL)
    passed = 0
    with Session(engine) as session:
        for label, query, expect_refusal in EVAL_CASES:
            start = time.perf_counter()
            res = asyncio.run(run_grounded_agent(session, query))
            elapsed = time.perf_counter() - start
            ok = (
                res.insufficient_evidence is True
                if expect_refusal
                else (not res.insufficient_evidence and len(res.citations) > 0)
            )
            if ok:
                passed += 1
            status = "PASS" if ok else "FAIL"
            print(
                f"{status} | {label:14s} | {elapsed:5.2f}s | "
                f"refusal={str(res.insufficient_evidence):5s} | citations={len(res.citations)}"
            )

    print(f"\nSummary: {passed}/{len(EVAL_CASES)} passed")


if __name__ == "__main__":
    main()

