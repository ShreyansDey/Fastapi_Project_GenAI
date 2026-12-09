# System Overview, Default Settings & Runbook

## 1. End-to-End Architecture (Mermaid Diagram)

```mermaid
flowchart TD
    USER["User Browser (React + Vite :5173)"] -->|Bearer JWT| AUTH["Supabase Auth"]
    USER -->|POST /chat/stream| API["FastAPI Backend (:8000)"]

    subgraph AGENT["Phase 5B: Pydantic AI Agent"]
        API --> AG["grounded_agent (Gemini 2.5 Flash)"]
        AG -->|Tool: search_filings| RET["Phase 5: Hybrid Retriever"]
        AG -->|Output: GroundedAnswer| VAL["Grounding Validator"]
    end

    subgraph RETRIEVAL["Phase 5: Hybrid Retrieval"]
        RET --> EMB["Ollama: nomic-embed-text (768 dims)"]
        RET --> FTS["Postgres FTS (search_vector)"]
        EMB --> VEC["pgvector Cosine Search (<=>)"]
        VEC --> RRF["Reciprocal Rank Fusion (RRF)"]
        FTS --> RRF
        RRF --> NBR["Neighbor Chunks (-1, +1)"]
    end

    VAL -->|Stream 0:'token'| USER
    VAL -->|Save ChatMessage + MessageCitation| DB["Supabase Postgres"]
    VEC -.-> DB
    FTS -.-> DB
```

---

## 2. Default Settings (`backend/app/config.py` & `frontend/.env`)

All backend settings live in **`backend/app/config.py`** (loaded from `backend/.env`):
- **Database & Auth:**
  - `DATABASE_URL`: Direct Supabase Postgres connection string.
  - `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`: Supabase project & auth keys.
- **Embeddings (Local Ollama):**
  - `OLLAMA_BASE_URL`: `http://localhost:11434` (default)
  - `OLLAMA_EMBEDDING_MODEL`: `nomic-embed-text` (768 dimensions)
  - `OPENAI_EMBEDDING_DIMENSIONS`: `768` (matches `document_chunks.embedding` vector size)
- **LLM (Gemini):**
  - `GEMINI_API_KEY`: Used by `GoogleModel("gemini-2.5-flash")` in `backend/app/agent/agent.py`.

Frontend settings live in **`frontend/.env`**:
- `VITE_API_BASE_URL`: `http://localhost:8000`
- `VITE_SUPABASE_URL` & `VITE_SUPABASE_ANON_KEY`

---

## 3. How to Run the System

Open **two terminals**:

### Terminal 1 — Backend (FastAPI)
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
- API: `http://localhost:8000`
- Interactive Docs: `http://localhost:8000/docs`

### Terminal 2 — Frontend (React + Vite)
```powershell
cd frontend
pnpm dev
```
- App: `http://localhost:5173`

*(Make sure **Ollama** is running in the background for `nomic-embed-text` embeddings.)*

---

## 4. Scripts, Tests & Migrations

All commands below are run from `backend/`:

### Unit Tests (Fast, Mocked DB & LLM)
```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_retrieval_unit.py tests/test_agent_unit.py -v
```

### Integration Test (Real Supabase + Ollama)
```powershell
.\.venv\Scripts\python.exe -m pytest -m integration tests/test_retrieval_integration.py -v
```

### Smoke-Test Retrieval Script (Prints Top 10-K Chunks)
```powershell
.\.venv\Scripts\python.exe -m scripts.smoke_retrieval
```

### Database Migrations (Alembic)
```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
```
