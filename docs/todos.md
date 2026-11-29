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
- [ ] Supabase & Database Models:
  - [ ] Initialize Alembic (`uv run alembic init alembic`)
  - [ ] Configure `alembic/env.py` to target direct `DATABASE_URL` and SQLAlchemy metadata
  - [x] Define SQLAlchemy models in `app/database/models.py`:
    - `users` (linked to Supabase auth users)
    - `chat_threads` & `chat_messages`
    - `source_documents`
    - `document_chunks` (with 1536-dim vector & tsvector)
    - `message_citations`
  - [ ] Create and run initial migration (`CREATE EXTENSION IF NOT EXISTS vector`, HNSW index, GIN index)
  - [ ] Apply migration: `uv run alembic upgrade head`

---

## Phase 3: Frontend Auth & Chat Shell
Scaffold the React SPA, connect Supabase authentication, and build the initial chat UI shell.

- [ ] Frontend Scaffold:
  - [ ] Scaffold Vite React SPA with TypeScript: `pnpm create vite . --template react-ts`
  - [ ] Install dependencies: `react-router-dom`, `@supabase/supabase-js`, `ai`, `@ai-sdk/react`
  - [ ] Configure Tailwind CSS + shadcn/ui components
- [ ] Supabase Auth in Frontend:
  - [ ] Supabase client helper (`src/lib/supabase.ts`)
  - [ ] Auth state context/hook (`useAuth`)
  - [ ] Login & Sign-up screen (Email auth)
  - [ ] Protected route wrapper for authenticated analysts
- [ ] Chat UI Shell & Initial Streaming:
  - [ ] Chat layout with sidebar (conversation threads) and main chat window
  - [ ] FastAPI backend authentication dependency (verifying Supabase JWT in `app/auth/dependencies.py`)
  - [ ] Stubbed `/chat/stream` endpoint emitting SSE events
  - [ ] Verify end-to-end connection: user logs in -> sends message -> receives streamed response

---

## Phase 4: Ingestion, Chunking & Embeddings
Download SEC filings, extract clean Markdown, generate embeddings, and populate Supabase.

- [ ] SEC Data Download:
  - [ ] Run `data/download.py` to fetch 10-K filings for AAPL, MSFT, NVDA, AMZN, GOOGL (2021–2025)
  - [ ] Verify downloaded HTML files and `manifest.json` in `data/downloads/`
- [ ] Parsing & Markdown Normalization:
  - [ ] Extract clean text and tabular sections while removing boilerplate
  - [ ] Preserve structural metadata (Item 1, Item 1A Risk Factors, Item 7 MD&A, page numbers)
- [ ] Chunking & Embeddings:
  - [ ] Semantic chunker with target token size and overlap
  - [ ] Generate 1536-dimensional embeddings with OpenAI `text-embedding-3-small`
  - [ ] Ingest source documents and chunks into Supabase Postgres

---

## Phase 5: Retrieval & Grounded AI Agent
Implement hybrid search and the PydanticAI document agent with strict citation enforcement.

- [ ] Hybrid Retrieval Engine:
  - [ ] Dense vector similarity search via `pgvector` (`document_chunks.embedding`)
  - [ ] Sparse lexical keyword search via Postgres full-text search (`document_chunks.search_vector`)
  - [ ] Reciprocal Rank Fusion (RRF) algorithm to merge ranked lists
  - [ ] Retrieve surrounding chunk context for grounding
- [ ] PydanticAI Agent:
  - [ ] Define agent schemas (`GroundedAnswer`, `Citation`, `SourcePassage`)
  - [ ] Define agent tools (`search_filings`, `read_chunk`, `read_surrounding_chunks`)
  - [ ] System prompt enforcing strict grounding: answer only from filings, no hallucinations, no investment advice
- [ ] Grounding Validator:
  - [ ] Validate that every citation matches a genuinely retrieved passage
  - [ ] Controlled fallback response when evidence is insufficient (`insufficient_evidence`)
- [ ] Complete Streaming Pipeline:
  - [ ] Connect PydanticAI agent output to `/chat/stream`
  - [ ] Persist conversation turns, messages, and citations to Supabase

---

## Phase 6: Frontend Citations & Source Inspection
Enhance the chat interface with source verification and citation capabilities.

- [ ] Citations & Source Passages:
  - [ ] Render inline citation badges (e.g. `[Apple 2024 10-K, Item 7, p. 32]`)
  - [ ] Source drawer/panel showing the exact filing excerpt and context on click
- [ ] Chat Polish:
  - [ ] Thread creation, deletion, and renaming
  - [ ] Empty state with suggested prompts from the client brief
  - [ ] Graceful error toasts and loading skeletons

---

## Phase 7: Verification, Evaluation & Railway Deployment
Test against the client brief requirements and deploy to production.

- [ ] Evaluation on 10 Client Brief Questions:
  - [ ] Run queries across Apple, Amazon, NVIDIA, Microsoft, Alphabet
  - [ ] Verify refusal when asked if GenAI improved margins
  - [ ] Check latency and token usage
- [ ] Deployment to Railway:
  - [ ] Deploy backend FastAPI service with production env vars
  - [ ] Deploy frontend Vite SPA service
  - [ ] Run production database migrations
  - [ ] Verify live application end-to-end
