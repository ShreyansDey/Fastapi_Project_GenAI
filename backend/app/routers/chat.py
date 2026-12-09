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
from collections.abc import AsyncGenerator
from datetime import UTC, datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent import run_grounded_agent
from app.auth import AuthenticatedUser, get_current_user
from app.database.models.chat_message import ChatMessage
from app.database.models.chat_thread import ChatThread
from app.database.models.message_citation import MessageCitation
from app.database.session import async_session_factory, ensure_user_exists, get_db
from app.schemas.chat import (
    ChatMessageResponse,
    ChatStreamRequest,
    ThreadCreate,
    ThreadResponse,
)

router = APIRouter(tags=["chat"])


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
) -> list[ChatMessage]:
    """Load ordered message history for a thread owned by the authenticated user."""
    await _get_owned_thread(db, thread_id, current_user.id)
    result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.thread_id == thread_id)
        .order_by(ChatMessage.created_at.asc())
    )
    return list(result.scalars().all())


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
    if thread.title == "New Chat":
        thread.title = user_text[:60] + ("..." if len(user_text) > 60 else "")
    thread.updated_at = datetime.now(UTC)
    await db.commit()

    async def event_generator() -> AsyncGenerator[str, None]:
        async with async_session_factory() as session:
            grounded = await session.run_sync(
                lambda sync_db: asyncio.run(run_grounded_agent(sync_db, user_text))
            )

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

            for citation in grounded.citations:
                session.add(
                    MessageCitation(
                        message_id=assistant_msg.id,
                        chunk_id=citation.chunk_id,
                        quote=citation.quote,
                    )
                )
            await session.commit()

    return StreamingResponse(
        event_generator(),
        media_type="text/plain; charset=utf-8",
        headers={
            "X-Vercel-AI-Data-Stream": "v1",
            "Cache-Control": "no-cache",
        },
    )
