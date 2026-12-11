# Driftwood Document Copilot

Full-stack RAG copilot for US SEC 10-K filings and Indian corporate reports, built with **FastAPI**, **Pydantic AI**, **React + Vite**, and **Supabase (`pgvector` + Full-Text Search)**.

---

## Running Locally

### Prerequisites
- Python 3.12+ with `uv`
- Node.js + `pnpm`
- Local **Ollama** running `nomic-embed-text` (`ollama pull nomic-embed-text`)
- A **Supabase** project + **Gemini API Key**

### 1. Backend (FastAPI)
```powershell
cd backend
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --port 8001
```
- API Docs: `http://localhost:8001/docs`

### 2. Frontend (React + Vite)
```powershell
cd frontend
pnpm install
pnpm dev
```
- App: `http://localhost:5173`

### 3. Ingesting Indian Corporate PDFs
1. Place PDFs in `data/indian_corpus/downloads/` and update `data/indian_corpus/manifest_india.json`.
2. Run:
```powershell
cd backend
uv run python -m scripts.ingest_indian_corpus
```

### 4. Running Tests
```powershell
cd backend
uv run pytest -m "not integration" -v
```
