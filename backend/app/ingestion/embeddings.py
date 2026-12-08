"""Provider-agnostic embedding client supporting Gemini, OpenAI, and Ollama.

Layman summary:
    Converts text chunks into 1,536-number "meaning fingerprints"
    (embeddings) using whichever AI provider you choose:
    - `gemini`: Google's free-tier Gemini embedding API
    - `openai`: OpenAI's `text-embedding-3-small`
    - `ollama`: 100% free local embeddings running on your own machine

Technical details:
    Exposes `embed_texts(texts, provider=..., batch_size=...)` returning
    `list[list[float]]`. Uses `httpx.AsyncClient` for Gemini REST
    (`batchEmbedContents` with `outputDimensionality=1536`) and Ollama
    (`/api/embed`), and `AsyncOpenAI` for OpenAI.
"""

from __future__ import annotations

import asyncio
from typing import Literal

import httpx
from openai import AsyncOpenAI

from app.config import settings

EmbeddingProvider = Literal["gemini", "openai", "ollama"]


async def _embed_openai(texts: list[str], batch_size: int) -> list[list[float]]:
    """Generate 1536-dim embeddings using OpenAI `text-embedding-3-small`."""
    client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
    vectors: list[list[float]] = []
    for start in range(0, len(texts), batch_size):
        batch = texts[start : start + batch_size]
        response = await client.embeddings.create(
            model=settings.OPENAI_EMBEDDING_MODEL,
            input=batch,
        )
        vectors.extend(item.embedding for item in response.data)
    return vectors


async def _embed_gemini(texts: list[str], batch_size: int) -> list[list[float]]:
    """Generate 1536-dim embeddings using Google Gemini's free-tier REST API."""
    if not settings.GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY is not set in backend/.env")

    model = "models/gemini-embedding-001"
    url = f"https://generativelanguage.googleapis.com/v1beta/{model}:batchEmbedContents"
    vectors: list[list[float]] = []

    async with httpx.AsyncClient(timeout=60.0) as client:
        for start in range(0, len(texts), batch_size):
            batch = texts[start : start + batch_size]
            requests = [
                {
                    "model": model,
                    "content": {"parts": [{"text": text}]},
                    "outputDimensionality": settings.OPENAI_EMBEDDING_DIMENSIONS,
                }
                for text in batch
            ]
            for attempt in range(5):
                resp = await client.post(
                    url,
                    params={"key": settings.GEMINI_API_KEY},
                    json={"requests": requests},
                )
                if resp.status_code == 429:
                    wait_s = 15 * (attempt + 1)
                    print(f"[RATE LIMIT] Gemini 429, waiting {wait_s}s before retry...")
                    await asyncio.sleep(wait_s)
                    continue
                resp.raise_for_status()
                break
            else:
                resp.raise_for_status()
            data = resp.json()
            vectors.extend(item["values"] for item in data["embeddings"])
            await asyncio.sleep(0.5)
    return vectors


async def _embed_ollama(texts: list[str], batch_size: int) -> list[list[float]]:
    """Generate embeddings locally using Ollama's `/api/embed` endpoint."""
    url = f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/embed"
    vectors: list[list[float]] = []

    async with httpx.AsyncClient(timeout=120.0) as client:
        for start in range(0, len(texts), batch_size):
            batch = texts[start : start + batch_size]
            resp = await client.post(
                url,
                json={"model": settings.OLLAMA_EMBEDDING_MODEL, "input": batch},
            )
            resp.raise_for_status()
            data = resp.json()
            vectors.extend(data["embeddings"])
    return vectors


async def embed_texts(
    texts: list[str],
    *,
    provider: EmbeddingProvider = "gemini",
    batch_size: int = 50,
) -> list[list[float]]:
    """Embed a list of text strings using the selected provider (`gemini`, `openai`, or `ollama`).

    Layman:
        Sends a list of text chunks to your chosen AI provider and returns
        one meaning vector per chunk.

    Technical:
        Dispatches to `_embed_gemini`, `_embed_openai`, or `_embed_ollama`
        in batches of `batch_size`.
    """
    if not texts:
        return []
    if provider == "gemini":
        return await _embed_gemini(texts, batch_size)
    if provider == "openai":
        return await _embed_openai(texts, batch_size)
    if provider == "ollama":
        return await _embed_ollama(texts, batch_size)
    raise ValueError(f"Unsupported embedding provider: {provider}")
