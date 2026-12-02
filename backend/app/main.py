"""FastAPI application entry point for Document Copilot.

Layman summary:
    This is the main front door of the backend server. It sets up who is
    allowed to talk to the API (CORS), registers all chat and auth routes,
    and provides a simple `/health` check to confirm the server is alive.

Technical details:
    Instantiates the `FastAPI` app, attaches `CORSMiddleware` configured from
    `settings.allowed_origins_list`, mounts `chat_router`, and exposes
    `GET /health` and `GET /auth/me`.
"""

from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.auth import AuthenticatedUser, get_current_user
from app.config import settings
from app.routers import chat_router

app = FastAPI(
    title="Document Copilot API",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Configure CORS so the React frontend can call this API from allowed origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router)


@app.get("/health")
async def health_check() -> dict[str, str]:
    """Return a simple status payload to verify the API server is running."""
    return {"status": "ok"}


@app.get("/auth/me")
async def get_me(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
) -> AuthenticatedUser:
    """Return the authenticated user's ID and email from their verified JWT.

    Layman:
        Lets the frontend double-check that the user's login token is valid.

    Technical:
        Protected route using `Depends(get_current_user)` to validate the
        Supabase Bearer token and serialize `AuthenticatedUser`.
    """
    return user
