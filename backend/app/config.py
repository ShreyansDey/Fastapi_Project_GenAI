"""Application configuration module for the Document Copilot backend.

Layman summary:
    This file is the single control panel for all secret keys, database URLs,
    and server settings. If any required key is missing from `backend/.env`,
    the server refuses to start so errors are caught immediately.

Technical details:
    Uses `pydantic-settings` (`BaseSettings`) to load and validate environment
    variables from `backend/.env` at import time, exposing a singleton
    `settings` instance across the entire backend.
"""

from pathlib import Path

from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict

# Base directory for the backend service
BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Validated environment settings for Supabase, Postgres, OpenAI, and CORS."""

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Supabase (Auth + API) ---
    SUPABASE_URL: str
    SUPABASE_ANON_KEY: str
    SUPABASE_SERVICE_ROLE_KEY: str

    # --- Postgres (Alembic + direct DB access) ---
    DATABASE_URL: str

    # --- OpenAI ---
    OPENAI_API_KEY: str
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
    OPENAI_EMBEDDING_DIMENSIONS: int = 768

    # --- Gemini (free-tier alternative) ---
    GEMINI_API_KEY: str | None = None

    # --- Ollama (local embeddings/LLM) ---
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_EMBEDDING_MODEL: str = "nomic-embed-text"

    # --- Observability (Langfuse) ---
    LANGFUSE_PUBLIC_KEY: str | None = None
    LANGFUSE_SECRET_KEY: str | None = None
    LANGFUSE_HOST: str = "https://cloud.langfuse.com"

    # --- Server / CORS ---
    ALLOWED_ORIGINS: str = (
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174,http://localhost:5175,http://127.0.0.1:5175"
    )

    @computed_field
    @property
    def allowed_origins_list(self) -> list[str]:
        """Parse comma-separated CORS origins into a clean list of URLs."""
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",") if origin.strip()]


# Instantiate single source of truth for configuration
settings = Settings()
