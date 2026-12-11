# Phase 10 — Production Deployment Guide (Railway)

## 1. Overview
You will deploy **two** services on Railway from your GitHub repository:
1. **Backend Service (`backend/`)**: FastAPI + Pydantic AI
2. **Frontend Service (`frontend/`)**: React + Vite SPA

*(Your **Supabase** database and auth are already hosted in the cloud!)*

---

## 2. Step 1 — Deploy Backend Service (`backend/`)

1. Go to [railway.app](https://railway.app) → **New Project** → **Deploy from GitHub repo** → select `Fastapi_Project_GenAI`.
2. In **Settings → Source → Root Directory**, set **`backend`**.
3. Set the **Start Command**:
   ```bash
   uv run uvicorn app.main:app --host 0.0.0.0 --port $PORT
   ```
4. In **Variables**, add all keys from `backend/.env`:
   - `DATABASE_URL`
   - `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`
   - `GEMINI_API_KEY`
   - `CORS_ORIGINS` (set to your Railway frontend URL once deployed, e.g. `https://your-frontend.up.railway.app`)
5. Run production database migrations (from Railway's service shell or locally against prod `DATABASE_URL`):
   ```bash
   uv run alembic upgrade head
   ```

---

## 3. Step 2 — Deploy Frontend Service (`frontend/`)

1. In the same Railway project, click **+ New** → **GitHub Repo** → select `Fastapi_Project_GenAI`.
2. In **Settings → Source → Root Directory**, set **`frontend`**.
3. In **Variables**, add:
   - `VITE_API_BASE_URL` = `https://<your-backend-service>.up.railway.app`
   - `VITE_SUPABASE_URL` = your Supabase URL
   - `VITE_SUPABASE_ANON_KEY` = your Supabase anon key
4. Set **Build Command**: `pnpm install && pnpm build`
5. Set **Start Command**: `pnpm preview --host 0.0.0.0 --port $PORT`

---

## 4. Step 3 — Verify Live End-to-End
1. Open your Railway frontend URL.
2. Sign in with `analyst1@driftwood.com` / `Password123!`.
3. Ask a question (e.g., *"How did Apple Services revenue perform?"*) and verify the streamed answer + clickable `SOURCES` drawer.
