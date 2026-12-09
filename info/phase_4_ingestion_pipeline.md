# Phase 4 — Ingestion Pipeline (SEC Filings → Supabase)

## 1. What Is Phase 4? (Layman Explanation)

In Phase 4, you took the **raw SEC 10-K HTML files** (for Apple, Amazon, NVIDIA, Microsoft, Alphabet) and **prepared them for search**:
1. **Cleaned the HTML** into readable Markdown, keeping track of sections and page numbers.
2. **Chopped each filing into small overlapping chunks** (so each paragraph fits nicely in memory and doesn't lose context at the edges).
3. **Generated AI embeddings** (768 numbers per chunk) and **Postgres full-text search vectors** (`tsvector`).
4. **Saved everything to Supabase** (`source_documents` + `document_chunks`), skipping any document that was already ingested (idempotent).

---

## 2. Visual Flow

```mermaid
flowchart LR
    HTML["Raw 10-K HTML + manifest.json"] --> MD["HTML -> Normalized Markdown"]
    MD --> CHUNK["Chunking (size + overlap + metadata)"]
    CHUNK --> EMB["Generate 768-dim Embeddings"]
    CHUNK --> TSV["Generate Postgres tsvector"]
    EMB --> DB["Store in Supabase (document_chunks)"]
    TSV --> DB
```

---

## 3. Technical Details & Key Files

- **`backend/app/ingestion/`**:
  - Parses `manifest.json` and writes `source_documents` rows (company, ticker, filing type, fiscal year).
  - Extracts clean Markdown from HTML while preserving section headings and page metadata.
  - Splits text into overlapping chunks with `chunk_index` and JSONB `metadata` (`ticker`, `fiscal_year`, `filing_type`, `company_name`).
  - Generates embeddings and stores `vector(768)` + `tsvector` in `document_chunks`.
  - Idempotent re-run: checks if a `source_document` already exists before re-ingesting.
- **Unit Tests**: Verified chunking logic and metadata extraction.
