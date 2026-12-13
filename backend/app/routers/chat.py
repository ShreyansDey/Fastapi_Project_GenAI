"""Chat thread CRUD and streaming response endpoints.

Layman summary:
    Handles everything related to conversations: listing past chats, starting
    a new chat, loading old messages, deleting a chat, and streaming the
    assistant's reply word-by-word while saving everything to the database.

Technical details:
    Exposes `/threads` CRUD routes and `POST /chat/stream` protected by
    `get_current_user`. Enforces strict thread ownership (`403 Forbidden` if
    `thread.user_id != current_user.id`) and streams replies using the
    Vercel AI SDK Data Stream Protocol (`0:"<token>"\\n`).
"""

import asyncio
import json
import logging
import time
from collections.abc import AsyncGenerator
from datetime import UTC, datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy import create_engine, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session, selectinload

from app.agent import run_grounded_agent
from app.auth import AuthenticatedUser, get_current_user
from app.config import settings
from app.database.models.chat_message import ChatMessage
from app.database.models.chat_thread import ChatThread
from app.database.models.message_citation import MessageCitation
from app.database.session import async_session_factory, ensure_user_exists, get_db
from app.observability.langfuse import trace_chat_turn
from app.schemas.chat import (
    ChatMessageResponse,
    ChatStreamRequest,
    CitationResponse,
    ThreadCreate,
    ThreadResponse,
    ThreadUpdate,
)

logger = logging.getLogger(__name__)
router = APIRouter(tags=["chat"])
_sync_engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)


async def _get_owned_thread(
    db: AsyncSession, thread_id: UUID, user_id: UUID
) -> ChatThread:
    """Fetch a thread and verify ownership, raising 404 or 403 otherwise.

    Layman:
        Makes sure the requested chat exists and belongs to the logged-in user.

    Technical:
        Queries `ChatThread` by `thread_id`. Raises `HTTPException(404)` if
        missing and `HTTPException(403)` if `thread.user_id != user_id`.
    """
    result = await db.execute(select(ChatThread).where(ChatThread.id == thread_id))
    thread = result.scalar_one_or_none()
    if thread is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat thread not found",
        )
    if thread.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this chat thread",
        )
    return thread


def _extract_user_message_text(messages: list[dict[str, Any]]) -> str:
    """Extract the latest user message text from AI SDK message format.

    Layman:
        Pulls the plain text of the user's newest question out of the request.

    Technical:
        Supports both string `content` (AI SDK v4) and `parts` arrays containing
        `{"type": "text", "text": "..."}` objects (AI SDK v5+).
    """
    if not messages:
        return ""
    last = messages[-1]
    if isinstance(last.get("content"), str) and last["content"]:
        return last["content"]
    parts = last.get("parts")
    if isinstance(parts, list):
        texts = [
            p.get("text", "")
            for p in parts
            if isinstance(p, dict) and p.get("type") == "text"
        ]
        return "".join(texts)
    return ""


@router.get("/threads", response_model=list[ThreadResponse])
async def list_threads(
    current_user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[ChatThread]:
    """List all chat threads belonging to the authenticated user, newest first."""
    result = await db.execute(
        select(ChatThread)
        .where(ChatThread.user_id == current_user.id)
        .order_by(ChatThread.updated_at.desc())
    )
    return list(result.scalars().all())


@router.post("/threads", response_model=ThreadResponse, status_code=status.HTTP_201_CREATED)
async def create_thread(
    payload: ThreadCreate,
    current_user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ChatThread:
    """Create a new chat thread for the authenticated user."""
    await ensure_user_exists(db, current_user)
    thread = ChatThread(user_id=current_user.id, title=payload.title)
    db.add(thread)
    await db.commit()
    await db.refresh(thread)
    return thread


@router.get("/threads/{thread_id}/messages", response_model=list[ChatMessageResponse])
async def get_thread_messages(
    thread_id: UUID,
    current_user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[ChatMessageResponse]:
    """Load ordered message history with citations for a thread owned by the user."""
    await _get_owned_thread(db, thread_id, current_user.id)
    result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.thread_id == thread_id)
        .options(selectinload(ChatMessage.citations).selectinload(MessageCitation.chunk))
        .order_by(ChatMessage.created_at.asc())
    )
    messages = list(result.scalars().all())
    responses: list[ChatMessageResponse] = []
    for msg in messages:
        citations = []
        sorted_citations = sorted(msg.citations, key=lambda c: c.citation_index)
        for cit in sorted_citations:
            meta = (cit.chunk.chunk_metadata or {}) if cit.chunk else {}
            citations.append(
                CitationResponse(
                    id=cit.id,
                    chunk_id=cit.chunk_id,
                    quote=cit.excerpt,
                    chunk_text=cit.chunk.chunk_text if cit.chunk else None,
                    ticker=meta.get("ticker"),
                    fiscal_year=meta.get("fiscal_year"),
                    filing_type=meta.get("filing_type"),
                    section=cit.section or meta.get("section"),
                    page_number=cit.page_number if cit.page_number is not None else meta.get("page_number"),
                )
            )
        responses.append(
            ChatMessageResponse(
                id=msg.id,
                thread_id=msg.thread_id,
                role=msg.role,
                content=msg.content,
                created_at=msg.created_at,
                citations=citations,
            )
        )
    return responses


@router.patch("/threads/{thread_id}", response_model=ThreadResponse)
async def update_thread(
    thread_id: UUID,
    payload: ThreadUpdate,
    current_user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ChatThread:
    """Rename a chat thread owned by the authenticated user."""
    thread = await _get_owned_thread(db, thread_id, current_user.id)
    thread.title = payload.title
    thread.updated_at = datetime.now(UTC)
    await db.commit()
    await db.refresh(thread)
    return thread


@router.delete("/threads/{thread_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_thread(
    thread_id: UUID,
    current_user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    """Delete a chat thread owned by the authenticated user."""
    thread = await _get_owned_thread(db, thread_id, current_user.id)
    await db.delete(thread)
    await db.commit()


@router.post("/chat/stream")
async def chat_stream(
    payload: ChatStreamRequest,
    current_user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> StreamingResponse:
    """Accept AI SDK message format, stream a stubbed reply, and persist messages.

    Layman:
        Saves the user's question, streams back a simulated AI answer word by
        word, and saves the AI's answer to the database once finished.

    Technical:
        Verifies thread ownership (`403` on mismatch), inserts the user
        `ChatMessage`, auto-titles `"New Chat"` threads from the first prompt,
        and returns a `StreamingResponse` emitting `0:"<token>"\\n` chunks
        with `X-Vercel-AI-Data-Stream: v1`.
    """
    thread = await _get_owned_thread(db, payload.thread_id, current_user.id)
    user_text = _extract_user_message_text(payload.messages)

    if not user_text.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message content cannot be empty",
        )

    # Persist user message immediately
    user_msg = ChatMessage(
        thread_id=thread.id,
        role="user",
        content=user_text,
    )
    db.add(user_msg)
    if thread.title in ("New Chat", "New conversation"):
        thread.title = user_text[:60] + ("..." if len(user_text) > 60 else "")
    thread.updated_at = datetime.now(UTC)
    await db.commit()

    async def event_generator() -> AsyncGenerator[str, None]:
        try:
            yield f"2:{json.dumps([{'type': 'status', 'step': 'Searching filings & analyzing context...'}])}\n"
            t0 = time.perf_counter()
            with Session(_sync_engine) as sync_db:
                grounded = await run_grounded_agent(sync_db, user_text)
            latency_ms = (time.perf_counter() - t0) * 1000.0

            yield f"2:{json.dumps([{'type': 'status', 'step': 'Verifying citations...'}])}\n"
            words = grounded.answer.split(" ")
            for i, word in enumerate(words):
                token = word if i == 0 else f" {word}"
                # Vercel AI SDK Data Stream Protocol text part: 0:"<token>"\n
                yield f"0:{json.dumps(token)}\n"
                await asyncio.sleep(0.02)

            # Persist assistant message and validated citations after stream completes
            async with async_session_factory() as session:
                assistant_msg = ChatMessage(
                    thread_id=thread.id,
                    role="assistant",
                    content=grounded.answer,
                )
                session.add(assistant_msg)
                await session.flush()

                for idx, citation in enumerate(grounded.citations, start=1):
                    session.add(
                        MessageCitation(
                            message_id=assistant_msg.id,
                            chunk_id=citation.chunk_id,
                            citation_index=idx,
                            excerpt=citation.quote,
                            page_number=citation.page_number,
                            section=citation.section,
                        )
                    )
                await session.commit()

            await trace_chat_turn(
                thread_id=str(thread.id),
                user_id=str(current_user.id),
                question=user_text,
                answer=grounded.answer,
                latency_ms=latency_ms,
                citations_count=len(grounded.citations),
            )
        except Exception as exc:
            logger.exception("Error during chat stream generation")
            yield f"0:{json.dumps(f'Error: {exc}')}\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/plain; charset=utf-8",
        headers={
            "X-Vercel-AI-Data-Stream": "v1",
            "Cache-Control": "no-cache",
        },
    )
