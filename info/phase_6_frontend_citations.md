# Phase 6 — Frontend Citations & Source Inspection (Trust UI)

## 1. What Is Phase 6? (Layman Explanation)

In Phase 5B, the backend started saving **citations** (`message_citations`) to Supabase. In **Phase 6**, we made those citations **visible and clickable** in the React UI:
- Every AI answer now shows clickable **Citation Badges** (e.g., `[1] AAPL · 2024 · 10-K · Item 7 · p. 32`).
- Clicking any badge opens a **Source Drawer** on the right showing the **exact quote** and the **full filing paragraph** from Supabase.
- Empty chats show **suggested starter questions** from the client brief.

---

## 2. Visual Flow

```mermaid
flowchart TD
    UI["ChatWindow.tsx"] -->|GET /threads/:id/messages| API["FastAPI: get_thread_messages()"]
    API -->|selectinload citations + chunk| DB[("Supabase Postgres")]
    DB -->|ChatMessageResponse + citations| UI
    UI -->|Renders| BADGE["CitationBadge.tsx"]
    BADGE -->|onClick| DRAWER["SourceDrawer.tsx (Quote + Full Passage)"]
```

---

## 3. Key Changes
- **Backend (`backend/app/schemas/chat.py`, `backend/app/routers/chat.py`)**:
  - Added `CitationResponse` and `citations` on `ChatMessageResponse`.
  - Updated `GET /threads/{thread_id}/messages` with `selectinload(ChatMessage.citations).selectinload(MessageCitation.chunk)`.
  - Added `PATCH /threads/{thread_id}` (`ThreadUpdate`) for thread renaming.
- **Frontend (`frontend/src/`)**:
  - `lib/api.ts`: Added `CitationRecord` and `renameThread(...)`.
  - `components/CitationBadge.tsx`: Clickable citation pill.
  - `components/SourceDrawer.tsx`: Slide-over panel displaying the cited quote and full `chunk_text`.
  - `components/chat/ChatWindow.tsx`: Wired `CitationBadge`, `SourceDrawer`, and suggested starter prompts.
