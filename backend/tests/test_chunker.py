"""Unit tests for Docling HierarchicalChunker and metadata extraction."""

from pathlib import Path

from app.ingestion.chunker import _split_oversized_text, chunk_markdown_file


def test_split_oversized_text_respects_limit() -> None:
    """Ensure oversized text blocks are split cleanly on line boundaries."""
    text = "\n".join(f"Line {i}: revenue data row" for i in range(100))
    parts = _split_oversized_text(text, max_chars=200)
    assert len(parts) > 1
    assert all(len(p) <= 200 for p in parts)


def test_chunk_markdown_file_extracts_sections_and_metadata(tmp_path: Path) -> None:
    """Verify HierarchicalChunker produces ordered chunks with section & filing metadata."""
    sample_md = tmp_path / "sample_10k.md"
    sample_md.write_text(
        "# Item 7. Management's Discussion and Analysis\n\n"
        "## Net Sales\n\n"
        "iPhone net sales increased during fiscal 2025.\n\n"
        "| Product | 2025 | 2024 |\n"
        "| --- | --- | --- |\n"
        "| iPhone | $201,183 | $200,583 |\n",
        encoding="utf-8",
    )

    chunks = chunk_markdown_file(
        sample_md,
        ticker="AAPL",
        company_name="Apple Inc.",
        filing_type="10-K",
        fiscal_year=2025,
    )

    assert len(chunks) >= 1
    assert [c.chunk_index for c in chunks] == list(range(len(chunks)))
    first = chunks[0]
    assert first.metadata["ticker"] == "AAPL"
    assert first.metadata["fiscal_year"] == 2025
    assert first.metadata["filing_type"] == "10-K"
    assert first.section is not None
    assert "Item 7" in first.section
