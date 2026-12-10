"""Pydantic AI agent for grounded SEC filing Q&A."""

from __future__ import annotations

from pydantic_ai import Agent
from pydantic_ai.models.google import GoogleModel
from pydantic_ai.providers.google import GoogleProvider
from sqlalchemy.orm import Session

from app.agent.prompts import SYSTEM_PROMPT
from app.agent.schemas import GroundedAnswer
from app.agent.tools import (
    AgentDeps,
    read_chunk,
    read_surrounding_chunks,
    search_filings,
)
from app.agent.validator import validate_grounded_answer
from app.config import settings

grounded_agent = Agent(
    GoogleModel(
        "gemini-2.5-flash",
        provider=GoogleProvider(api_key=settings.GEMINI_API_KEY or "missing-key"),
    ),
    deps_type=AgentDeps,
    output_type=GroundedAnswer,
    system_prompt=SYSTEM_PROMPT,
    tools=[search_filings, read_chunk, read_surrounding_chunks],
)


async def run_grounded_agent(
    session: Session,
    user_query: str,
) -> GroundedAnswer:
    """Run the grounded agent and validate its citations."""
    if not settings.GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is not configured in backend/.env")
    deps = AgentDeps(session=session)
    result = await grounded_agent.run(user_query, deps=deps)
    return validate_grounded_answer(result.output, deps.retrieved_chunk_ids)
