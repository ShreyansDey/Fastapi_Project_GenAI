# Phase 7 — Multi-Dataset Ingestion (Indian Companies & Transcripts)

## 1. What Is Phase 7? (Layman Explanation)

In Phases 4–6, our copilot only knew about **US SEC 10-K filings** (Apple, NVIDIA, Microsoft, Amazon, Alphabet). In **Phase 7**, we expanded the system so you can also ingest **Indian corporate Annual Reports & Earnings Call Transcripts** (PDFs in INR Crores/Lakhs) and filter by market/company:

1. **PyMuPDF Parser (`indian_pdf.py`):** Reads PDFs page-by-page, detects `crores` vs `lakhs`, and chunks text with `page_number` metadata.
2. **Multi-Dataset Ingestion (`ingest_indian_corpus.py`):** Embeds chunks using local **Ollama (`nomic-embed-text`, 768 dims)** and stores them in Supabase `document_chunks` with `market: "India"` and `currency: "INR"`.
3. **Dataset Filters (`DataSourceFilter.tsx`):** Lets analysts filter by Market (`US` vs `India`) and Ticker (`AAPL`, `RELIANCE`, `TCS`, etc.).
4. **Developer Experience:** Added `structlog` configuration (`logging_config.py`) and a complete **"Running Locally"** guide in `README.md`.

---

## 2. Visual Flow

```mermaid
flowchart TD
    PDF["Indian Annual Report / Transcript PDF"] --> PYMUPDF["parse_pdf_pages() (PyMuPDF)"]
    PYMUPDF --> SCALE["detect_currency_scale() (crores / lakhs)"]
    SCALE --> CHUNK["chunk_pages() (size=1200, overlap=200)"]
    CHUNK --> EMB["Ollama: nomic-embed-text (768 dims)"]
    EMB --> DB[("Supabase: document_chunks")]
```
