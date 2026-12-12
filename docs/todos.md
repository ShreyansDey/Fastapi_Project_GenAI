# Implementation Checklist — Document Copilot

This checklist is structured directly following Dave Ebbelaar's build guide: **"Build a Full-Stack GenAI Project in 4 Hours (FastAPI, React, Supabase)"**.

---

## Phase 1: Environment Setup & Project Configuration
Set up developer toolchains, external services, and environment files.

- [x] Python & Virtual Environment:
  - [x] Pin backend to Python 3.12 (`uv python pin 3.12`)
  - [x] Create virtual environment (`uv venv`)
  - [x] Activate virtual environment (`.venv\Scripts\activate`)
- [x] Install Frontend Toolchain:
  - [x] Install `pnpm` globally (`npm install -g pnpm`)
- [x] Configure External Services & Environment Variables:
  - [x] Set up Supabase project (Auth + Postgres + `pgvector`)
  - [x] Fill in `backend/.env` (Supabase URLs, Service Role Key, Direct `DATABASE_URL`, OpenAI Key)
  - [x] Fill in `frontend/.env` (`VITE_API_BASE_URL`, `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`)

---

## Phase 2: Backend Foundation & Database
Establish the FastAPI application, database connection, SQLAlchemy models, and Alembic migrations.

- [x] Backend Dependencies:
  - [x] Install core dependencies via `uv add`:
    - `fastapi`, `uvicorn`, `pydantic`, `pydantic-settings`, `httpx`, `structlog`, `openai`, `supabase`, `pydantic-ai`, `sqlalchemy`, `alembic`, `psycopg[binary]`, `pgvector`
  - [x] Install dev dependencies: `pytest`, `ruff`
- [x] FastAPI Core Setup:
  - [x] Settings configuration in `app/config.py` using `pydantic-settings`
  - [x] FastAPI app factory with CORS middleware in `app/main.py`
  - [x] Healthcheck route (`GET /health`)
- [x] Supabase & Database Models:
  - [x] Initialize Alembic (`uv run alembic init alembic`)
  - [x] Configure `alembic/env.py` to target direct `DATABASE_URL` and SQLAlchemy metadata
  - [x] Define SQLAlchemy models in `app/database/models/`:
    - `users` (linked to Supabase auth users)
    - `chat_threads` & `chat_messages`
    - `source_documents`
    - `document_chunks` (with 1536-dim vector & tsvector)
    - `message_citations`
  - [x] Create initial migration (`CREATE EXTENSION IF NOT EXISTS vector`, HNSW index, GIN index)
  - [x] Apply migration: `uv run alembic upgrade head`

---

## Phase 3: Frontend Auth & Chat Shell
Scaffold the React SPA, connect Supabase authentication, and build the initial chat UI shell.

- [x] Backend Auth Setup:
  - [x] `app/database/supabase.py` — Supabase client factory (admin service role and user clients)
  - [x] `app/auth/dependencies.py` — verify `Authorization: Bearer <supabase_jwt>`, expose `get_current_user`
  - [x] Reject missing/expired tokens with `401 Unauthorized` before downstream processing
  - [x] Test route `GET /auth/me` on FastAPI app
- [x] Frontend Setup & Client Utilities:
  - [x] Scaffold Vite + React + TypeScript + Tailwind + shadcn (`frontend/`)
  - [x] `src/lib/env.ts` — validate `VITE_API_BASE_URL`, `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`
  - [x] `src/lib/supabase.ts` — browser Supabase client
  - [x] `src/lib/http.ts` + `src/lib/api.ts` — fetch wrapper with automatic bearer token
- [x] Supabase Auth in Frontend:
  - [x] Auth state context/hook (`useAuth`)
  - [x] Sign-in / sign-up pages (email only, no SSO)
  - [x] Protected routes — redirect unauthenticated users to login
  - [x] Verify: sign up, sign in, token reaches backend on test endpoint
## Phase 3 — Chat shell (vertical slice, stubbed)
Goal: end-to-end chat UI streaming from FastAPI, no real retrieval yet.

**Backend**
- [x] Chat thread CRUD: list threads, create thread, load message history
- [x] `POST /chat/stream` — accepts AI SDK message format, streams a stubbed assistant reply
- [x] Persist user + assistant messages to `chat_messages` after stream completes
- [x] `403` when user accesses another user's thread

**Frontend**
- [x] React Router: login, chat list, chat thread routes
- [x] AI SDK chat primitives pointed at `POST /chat/stream` with Supabase bearer token
- [x] Thread sidebar (past conversations)
- [x] Basic message list + input + streaming indicator
- [ ] Verify: create thread, send message, see streamed stub response, reload and see history

---

## Phase 4 — Ingestion pipeline
Goal: SEC filings in the corpus are parsed, chunked, embedded, and stored in Supabase.

- [x] `ingest/` scripts (or CLI entrypoint) for one-off corpus loading
- [x] HTML -> normalized Markdown extraction (preserve page/section metadata)
- [x] Chunking strategy (size + overlap; store chunk index, page, section, ticker, filing type, year)
- [x] Write `source_documents` rows with filing metadata from `manifest.json`
- [x] Write `document_chunks` rows with text + metadata
- [x] OpenAI embedding generation -> store `vector(1536)` per chunk
- [x] Generated `tsvector` populated for full-text search
- [x] Idempotent re-run (skip already-ingested documents)
- [x] Unit tests: chunking logic, metadata extraction
- [x] Run ingestion on full sample corpus (25 filings x 5 companies)
- [x] Verify: chunks exist in Supabase; spot-check a known passage (e.g. Apple revenue mix table)

---

## Phase 5 — Retrieval
Goal: a user question returns ranked, relevant source passages.

- [x] `retrieval/queries.py` — pgvector semantic search over `document_chunks` (with optional `ticker` / `fiscal_year` metadata filters)
- [x] `retrieval/queries.py` — Postgres full-text search over `search_vector` (with optional `ticker` / `fiscal_year` metadata filters)
- [x] `retrieval/fusion.py` — Reciprocal Rank Fusion (RRF) in Python
- [x] `retrieval/retriever.py` — query -> fused ranked passages + neighbor chunks (multi-provider query embedding)
- [x] Unit tests: fusion ranking, query assembly (mock DB)
- [x] Integration test (`@pytest.mark.integration`): real query against ingested corpus
- [x] Verify: test queries from client brief return relevant chunks (manual or scripted)

## Phase 5B: Grounded AI Agent & Streaming
- [x] PydanticAI Agent:
  - [x] Define agent schemas (`GroundedAnswer`, `Citation`, `SourcePassage`)
  - [x] Define agent tools (`search_filings`, `read_chunk`, `read_surrounding_chunks`)
  - [x] System prompt enforcing strict grounding: answer only from filings, no hallucinations, no investment advice
- [x] Grounding Validator:
  - [x] Validate that every citation matches a genuinely retrieved passage
  - [x] Controlled fallback response when evidence is insufficient (`insufficient_evidence`)
- [x] Complete Streaming Pipeline:
  - [x] Connect PydanticAI agent output to `/chat/stream`
  - [x] Persist conversation turns, messages, and citations to Supabase

---

## Phase 6: Frontend Citations & Source Inspection
Enhance the chat interface with source verification and citation capabilities.

- [x] Citations & Source Passages:
  - [x] Render inline citation badges (e.g. `[Apple 2024 10-K, Item 7, p. 32]`)
  - [x] Source drawer/panel showing the exact filing excerpt and context on click
- [x] Chat Polish:
  - [x] Thread creation, deletion, and renaming
  - [x] Empty state with suggested prompts from the client brief
  - [x] Graceful error toasts and loading skeletons

---

## Phase 7: Multi-Dataset Ingestion (Adding Indian Companies & Transcripts)
Expand the corpus to include Indian listed companies (e.g., Reliance Industries, TCS, Infosys, HDFC Bank) alongside US SEC filings.

- [x] Indian Financial Corpus Ingestion Pipeline:
  - [x] Source Annual Reports & Quarterly Results (PDF format from BSE/NSE / Investor Relations)
  - [x] Build robust PDF parser (`pymupdf` / `pdfplumber`) to extract structured text, tables, and page numbers from Indian financial reports
  - [x] Implement currency & unit normalization metadata (handling INR Crores/Lakhs vs USD Millions/Billions)
  - [x] Ingest earnings call transcripts (PDF/text) for qualitative management commentary
- [x] Chat UI Dataset & Source Filtering:
  - [x] Add dataset/source filtering in the chat UI (filter by country/market [US vs India], company/ticker, filing type, or fiscal year)
- [x] Developer Experience:
  - [x] Add structured `structlog` logging across backend modules
  - [x] Add comprehensive "Running Locally" guide in `README.md`

---

## Phxse 8: Verification & Evaluation (Pilot Readinessx
Test against the client brief requirements to ensure high-accuracy xesponses and system stability.

- [x] Evaluation on 10 Client Brief Questions:
  - [x] Run queries across Apple, Amazon, NVIDIA, Microsoft, Alphabet
  - [x] Verify refusal when asked if GenAI improved margins
  - [x] Check latency and token usage per turn

---

## Phase 9: Massive System Improvements & Enterprise Readiness
- [ ] Retrieval & RAG Quality:
  - [x] Implement Cross-Encoder re-ranking (`bge-reranker`) on retrieved chunks
  - [ ] Add hierarchical parent-child chunking for broader structural context
- [ ] Evaluation & Testing:
  - [ ] Set up automated RAG evaluation test suite (RAGas: context precision/recall, faithfulness)
- [ ] Structured Data & Analysis:
  - [ ] Enhance table parsing for financial statements (Balance Sheets, Income Statements)
  - [x] Add numeric reasoning / calculation tool for the PydanticAI agent
- [ ] Performance & Caching:
  - [x] Implement semantic query caching via pgvector similarity
  - [x] Track token usage and estimated cost per chat turn
- [ ] Security & UX Polish:
  - [ ] Enable robust Supabase Row Level Security (RLS) policies on all tables
  - [ ] Add multi-document competitor comparison view and export to Markdown/PDF
- [ ] Observability & Agent Transparency:
  - [ ] Integrate LLM tracing (Langfuse) to monitor latency, prompts, and token usage per turn
  - [ ] Stream live agent reasoning steps (e.g. "Searching SEC filings...", "Reading chunk...", "Verifying citations...") in the chat UI
- [x] CI/CD & Security Hardening:
  - [x] Add GitHub Actions CI workflow running `pytest` and `ruff` on every PR
  - [x] Implement API rate limiting (`slowapi`) and prompt injection guardrails

---

## Phase 10: Production Deployment to Railway
Deploy backend and frontend services to production on Railway.

- [ ] Deploy backend FastAPI service with production env vars
- [ ] Deploy frontend Vite SPA service
- [ ] Run production database migrations
- [ ] Verify live application end-to-end
