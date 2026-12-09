# Phase 3 — Frontend Auth & Stubbed Chat Shell

## 1. What Is Phase 3? (Layman Explanation)

In Phase 3, you built the **front door** (Login/Signup) and a **working chat screen** that talks to your FastAPI backend—before any real AI or search was wired in:
- Users can sign up / log in with **Supabase Auth** (email + password).
- The React frontend automatically attaches the user's **JWT token** (`Authorization: Bearer <token>`) to every API request.
- FastAPI verifies the token (`401` if missing/invalid, `403` if trying to open someone else's chat).
- Sending a message in the chat UI streams back a **stubbed** response word-by-word and saves the conversation to Supabase.

---

## 2. Visual Flow (Auth + Chat Shell)

```mermaid
sequenceDiagram
    participant U as User (React SPA)
    participant S as Supabase Auth
    participant API as FastAPI Backend
    participant DB as Supabase Postgres

    U->>S: Sign in (email + password)
    S-->>U: Returns JWT Access Token
    U->>API: POST /chat/stream (Bearer JWT)
    API->>API: get_current_user() verifies JWT
    API->>DB: Verify thread ownership (403 if not owner)
    API-->>U: Stream 0:"<token>" (Vercel AI SDK format)
    API->>DB: Save user + assistant ChatMessage
```

---

## 3. Technical Details & Key Files

- **Backend Auth (`backend/app/auth/dependencies.py`)**: Extracts and verifies the Supabase JWT, exposing `get_current_user` for protected routes (`GET /auth/me`, `/threads`, `/chat/stream`).
- **Backend Chat Router (`backend/app/routers/chat.py`)**:
  - `GET /threads`, `POST /threads`, `GET /threads/{id}/messages`: Full CRUD for chat history.
  - `POST /chat/stream`: Accepts Vercel AI SDK message format, streams `0:"<token>"\n` with `X-Vercel-AI-Data-Stream: v1`, and persists turns to `chat_messages`.
- **Frontend (`frontend/src/`)**:
  - `lib/env.ts`: Validates `VITE_API_BASE_URL`, `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`.
  - `lib/supabase.ts`: Browser Supabase client.
  - `lib/http.ts` & `lib/api.ts`: Fetch wrapper that injects the Supabase bearer token automatically.
  - React Router pages for Login, Signup, Protected Routes, Thread Sidebar, and Message List.
