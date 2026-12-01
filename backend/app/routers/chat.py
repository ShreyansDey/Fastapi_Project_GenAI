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

from app.auth import AuthenticatedUser, get_current_user
from app.database.models.chat_message import ChatMessage
from app.database.models.chat_thread import ChatThread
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
    """Fetch a thread and verify ownership, raising 404 or 403 otherwise."""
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
    """Extract the latest user message text from AI SDK message format."""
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
    """List all chat threads belonging to the authenticated user."""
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
    """Accept AI SDK message format, stream a stubbed reply, and persist messages."""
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

    stub_reply = (
        f"[Stubbed Copilot Response] You asked: \"{user_text}\". "
        "In Phase 5, this will stream grounded answers with citations from SEC 10-K filings."
    )

    async def event_generator() -> AsyncGenerator[str, None]:
        words = stub_reply.split(" ")
        for i, word in enumerate(words):
            token = word if i == 0 else f" {word}"
            # Vercel AI SDK Data Stream Protocol text part: 0:"<token>"\n
            yield f"0:{json.dumps(token)}\n"
            await asyncio.sleep(0.04)

        # Persist assistant message after stream completes
        async with async_session_factory() as session:
            assistant_msg = ChatMessage(
                thread_id=thread.id,
                role="assistant",
                content=stub_reply,
            )
            session.add(assistant_msg)
            await session.commit()

    return StreamingResponse(
        event_generator(),
        media_type="text/plain; charset=utf-8",
        headers={
            "X-Vercel-AI-Data-Stream": "v1",
            "Cache-Control": "no-cache",
        },
    )
