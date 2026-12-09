# Phases 1 & 2 — Environment Setup, FastAPI Foundation & Database

## 1. What Are Phases 1 & 2? (Layman Explanation)

Before writing any AI code, you need a **house** for your app to live in:
- **Phase 1 (Tools & Keys):** Installed Python 3.12 (`uv`), `pnpm` for React, and connected **Supabase** (your cloud Postgres database + user login system) via `.env` files.
- **Phase 2 (Backend & Database Tables):** Built the **FastAPI** server (`app/main.py`) and designed the **database tables** (`users`, `chat_threads`, `chat_messages`, `source_documents`, `document_chunks`, `message_citations`) using **SQLAlchemy** and **Alembic** migrations.

---

## 2. Database Schema (Visual)

```mermaid
erDiagram
    users ||--o{ chat_threads : owns
    chat_threads ||--o{ chat_messages : contains
    chat_messages ||--o{ message_citations : cites
    source_documents ||--o{ document_chunks : splits_into
    document_chunks ||--o{ message_citations : referenced_by
```

---

## 3. Technical Details & Key Files

- **`backend/app/config.py`**: Single source of truth for all environment variables (`DATABASE_URL`, `SUPABASE_URL`, `GEMINI_API_KEY`, `OLLAMA_BASE_URL`, `OLLAMA_EMBEDDING_MODEL`). Uses `pydantic-settings` so missing required keys fail fast on startup.
- **`backend/app/main.py`**: FastAPI app factory with CORS middleware and `GET /health` healthcheck.
- **`backend/app/database/models/`**:
  - `document_chunk.py`: Stores `chunk_text`, `embedding` (`pgvector` `Vector(768)`), `search_vector` (`TSVECTOR` for Postgres Full-Text Search), and JSONB `metadata`.
  - `chat_thread.py` & `chat_message.py`: Stores conversations and individual user/assistant turns.
  - `message_citation.py`: Links an assistant message to the exact `document_chunks` row it cited.
- **Alembic (`backend/alembic/`)**: Enabled `CREATE EXTENSION IF NOT EXISTS vector`, created HNSW vector index + GIN full-text index, and applied migrations (`uv run alembic upgrade head`).
