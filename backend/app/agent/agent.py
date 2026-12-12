"""Pydantic AI agent for grounded SEC filing Q&A."""

from __future__ import annotations

import time

import structlog
from pydantic_ai import Agent
from pydantic_ai.models.google import GoogleModel
from pydantic_ai.providers.google import GoogleProvider
from sqlalchemy.orm import Session

from app.agent.guardrails import is_prompt_injection
from app.agent.prompts import SYSTEM_PROMPT
from app.agent.schemas import GroundedAnswer
from app.agent.tools import (
    AgentDeps,
    calculate_financial_metric,
    read_chunk,
    read_surrounding_chunks,
    search_filings,
)
from app.agent.validator import INSUFFICIENT_EVIDENCE_MESSAGE, validate_grounded_answer
from app.cache.semantic_cache import query_cache
from app.config import settings

logger = structlog.get_logger(__name__)

grounded_agent = Agent(
    GoogleModel(
        "gemini-3.5-flash-lite",
        provider=GoogleProvider(api_key=settings.GEMINI_API_KEY or "missing-key"),
    ),
    deps_type=AgentDeps,
    output_type=GroundedAnswer,
    system_prompt=SYSTEM_PROMPT,
    tools=[
        search_filings,
        read_chunk,
        read_surrounding_chunks,
        calculate_financial_metric,
    ],
)


async def run_grounded_agent(
    session: Session,
    user_query: str,
) -> GroundedAnswer:
    """Run the grounded agent with guardrails, semantic cache, and citation validation."""
    if not settings.GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is not configured in backend/.env")
    if is_prompt_injection(user_query):
        return GroundedAnswer(
            answer=INSUFFICIENT_EVIDENCE_MESSAGE,
            citations=[],
            insufficient_evidence=True,
        )

    cached = query_cache.get(user_query)
    if cached is not None:
        return cached

    start = time.perf_counter()
    deps = AgentDeps(session=session)
    result = await grounded_agent.run(user_query, deps=deps)
    elapsed = time.perf_counter() - start
    usage = result.usage
    logger.info(
        "grounded_agent_turn",
        latency_s=round(elapsed, 2),
        input_tokens=usage.input_tokens,
        output_tokens=usage.output_tokens,
        citations=len(result.output.citations),
    )
    validated = validate_grounded_answer(result.output, deps.retrieved_chunk_ids)
    query_cache.set(user_query, validated)
    return validated
