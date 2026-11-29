# Document Copilot — Backend Service

FastAPI backend service for Document Copilot, providing authenticated SEC filing retrieval, hybrid search (dense + full-text), PydanticAI agent orchestration, and streaming AI SDK responses.

---

## 🛠️ Prerequisites & Environment

- **Python**: 3.12+ (managed via `uv`)
- **Package Manager**: [uv](https://docs.astral.sh/uv/)

### 1. Environment Setup

Create your `.env` file from the provided template:

```bash
cp .env.example .env
```

Ensure the following variables are filled in your `.env`:
- **Supabase**: `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`
- **Postgres Database**: `DATABASE_URL` (direct session connection to Supabase Postgres)
- **OpenAI**: `OPENAI_API_KEY`
- **CORS**: `ALLOWED_ORIGINS` (defaults to `http://localhost:5173`)

### 2. Virtual Environment & Dependencies

The project uses `uv` to manage dependencies cleanly and deterministically:

```bash
# Pin Python 3.12 for this service
uv python pin 3.12

# Sync all dependencies from uv.lock
uv sync
```

To activate the virtual environment manually:
- **PowerShell**: `.venv\Scripts\Activate.ps1`
- **Command Prompt**: `.venv\Scripts\activate.bat`
- **macOS / Linux**: `source .venv/bin/activate`

*(Note: With `uv`, you don't need to manually activate the virtual environment — any command run with `uv run <command>` will automatically use `.venv`.)*

---

## 🚀 Running the App

### Start Development Server

Run Uvicorn with automatic reload on code changes:

```bash
uv run uvicorn app.main:app --reload
```

The server starts at `http://127.0.0.1:8000`.

### Key Endpoints

- **Health Check**: [http://localhost:8000/health](http://localhost:8000/health) &rarr; `{"status": "ok"}`
- **Interactive Swagger Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc Documentation**: [http://localhost:8000/redoc](http://localhost:8000/redoc)

---

## 📦 Managing Dependencies

Use `uv add` to install new libraries rather than `pip`:

```bash
# Add a runtime dependency
uv add <package_name>

# Add a development/testing dependency
uv add --dev <package_name>

# Remove a dependency
uv remove <package_name>
```

---

## 🗄️ Database Migrations (Alembic)

Database schema changes are managed via SQLAlchemy models and Alembic migrations targeting Supabase Postgres.

> ⚠️ **Important**: Always use the direct/session `DATABASE_URL` (`db.<ref>.supabase.co:5432`), not the transaction pooler URL (`pooler.supabase.com`), as DDL and migrations require session behavior.

### Migration Commands

```bash
# 1. Initialize Alembic (one-time setup)
uv run alembic init alembic

# 2. Generate a new migration after modifying models in app/database/models.py
uv run alembic revision --autogenerate -m "describe_changes"

# 3. Apply all pending migrations to the database
uv run alembic upgrade head

# 4. Check current migration state
uv run alembic current

# 5. Rollback the last applied migration
uv run alembic downgrade -1
```

---

## 🧪 Testing & Code Quality

### Linting & Formatting (Ruff)

```bash
# Check code for lint errors
uv run ruff check .

# Automatically fix fixable lint issues
uv run ruff check --fix .

# Format code
uv run ruff format .
```

### Running Tests (Pytest)

```bash
# Run unit test suite (fast, offline)
uv run pytest

# Run integration tests (requires live external credentials)
uv run pytest -m "integration"
```

---

## 📁 Project Architecture & Layout

```text
backend/
├── app/
│   ├── main.py          # FastAPI app entrypoint & CORS middleware
│   ├── config.py        # Pydantic Settings — single source of truth for env
│   ├── api/             # API routes (chat, threads, health)
│   ├── auth/            # Supabase JWT verification & user dependency
│   ├── chat/            # Turn orchestration & streaming response emitters
│   ├── assistant/       # PydanticAI agent, schemas, tools, and prompts
│   ├── retrieval/       # Hybrid search (pgvector + FTS + RRF rank fusion)
│   ├── grounding/       # Citation validation & evidence-checking policies
│   └── database/        # SQLAlchemy models & Supabase client instances
├── alembic/             # Database migration versions and env.py
├── tests/               # Unit and integration test suites
├── pyproject.toml       # Project metadata & pinned dependencies
├── uv.lock              # Lockfile for reproducible builds
├── .env                 # Local environment secrets (gitignored)
└── .env.example         # Template for environment variables
```

---

## 📌 Development Guidelines

1. **Configuration**: Always import settings from `app.config.settings`. Never call `os.getenv` or `load_dotenv` in application code.
2. **Async by Default**: Use `async def` for all route handlers and I/O-bound functions (database queries, network requests, external APIs).
3. **Validate at Boundaries**: Trust internal code and framework guarantees; validate only at HTTP inputs (`Pydantic` schemas) and external API responses.
4. **Grounded AI**: The PydanticAI assistant must strictly answer from retrieved SEC chunks and cite every claim with company, year, section, and page number.
