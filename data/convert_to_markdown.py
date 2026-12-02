"""Convert downloaded SEC 10-K HTML filings to Markdown using Docling.

Layman summary:
    Takes the raw SEC 10-K web pages (.htm/.html) saved in `data/downloads/`
    and converts each one into a clean, readable Markdown (.md) document
    inside `data/markdown/`, keeping the exact same year folders.

Technical details:
    Walks `DOWNLOADS_DIR` recursively for `.htm`/`.html` files, invokes
    `docling.document_converter.DocumentConverter`, and writes the resulting
    Markdown via `result.document.export_to_markdown()`. Existing `.md` files
    are skipped unless `--overwrite` is passed. Also clones `manifest.json`
    into `MARKDOWN_DIR` with file extensions rewritten to `.md`.

Usage:
    uv run --project backend python data/convert_to_markdown.py
    uv run --project backend python data/convert_to_markdown.py --overwrite
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from docling.backend.html_backend import HTMLDocumentBackend
from docling.datamodel.base_models import InputFormat
from docling.document_converter import DocumentConverter, HTMLFormatOption

DATA_DIR = Path(__file__).resolve().parent
DOWNLOADS_DIR = DATA_DIR / "downloads"
MARKDOWN_DIR = DATA_DIR / "markdown"


def convert_all(overwrite: bool = False) -> None:
    """Convert every HTML filing in `data/downloads/` into `data/markdown/`.

    Layman:
        Finds all downloaded 10-K HTML files, converts each one to Markdown,
        saves it in the matching year folder, and updates `manifest.json`.

    Technical:
        Iterates sorted `.htm`/`.html` paths under `DOWNLOADS_DIR`, maps each
        relative path to `MARKDOWN_DIR` with `.md` suffix, and runs Docling's
        `DocumentConverter.convert()`. Updates `manifest.json` string paths
        from `.htm`/`.html` to `.md`.
    """
    if not DOWNLOADS_DIR.exists():
        raise FileNotFoundError(f"Downloads directory not found: {DOWNLOADS_DIR}")

    MARKDOWN_DIR.mkdir(parents=True, exist_ok=True)
    # Force HTMLDocumentBackend for both HTML and iXBRL (.htm) SEC filings so
    # Docling parses the HTML directly without attempting remote XBRL taxonomy fetches.
    converter = DocumentConverter(
        format_options={
            InputFormat.HTML: HTMLFormatOption(backend=HTMLDocumentBackend),
            InputFormat.XML_XBRL: HTMLFormatOption(backend=HTMLDocumentBackend),
        }
    )

    html_files = sorted(
        p for p in DOWNLOADS_DIR.rglob("*") if p.is_file() and p.suffix.lower() in {".htm", ".html"}
    )

    if not html_files:
        print(f"No HTML files found in {DOWNLOADS_DIR}")
        return

    print(f"Found {len(html_files)} HTML filing(s) in {DOWNLOADS_DIR}")

    converted = 0
    skipped = 0
    failed = 0

    for html_path in html_files:
        rel_path = html_path.relative_to(DOWNLOADS_DIR)
        md_path = (MARKDOWN_DIR / rel_path).with_suffix(".md")
        md_path.parent.mkdir(parents=True, exist_ok=True)

        if md_path.exists() and not overwrite:
            print(f"[SKIP] {rel_path} -> {md_path.relative_to(DATA_DIR)} (already exists)")
            skipped += 1
            continue

        try:
            print(f"[CONVERTING] {rel_path} ...")
            result = converter.convert(html_path)
            markdown_text = result.document.export_to_markdown()
            md_path.write_text(markdown_text, encoding="utf-8")
            print(f"[OK] Saved {md_path.relative_to(DATA_DIR)}")
            converted += 1
        except Exception as exc:
            print(f"[ERROR] Failed to convert {rel_path}: {exc}")
            failed += 1

    # Copy and update manifest.json if present so downstream ingestion knows the .md paths
    src_manifest = DOWNLOADS_DIR / "manifest.json"
    if src_manifest.exists():
        manifest_text = src_manifest.read_text(encoding="utf-8")
        manifest_data = json.loads(manifest_text)
        updated_text = json.dumps(manifest_data, indent=2)
        updated_text = updated_text.replace('.html"', '.md"').replace('.htm"', '.md"')
        dst_manifest = MARKDOWN_DIR / "manifest.json"
        dst_manifest.write_text(updated_text, encoding="utf-8")
        print(f"[OK] Updated manifest written to {dst_manifest.relative_to(DATA_DIR)}")

    print(f"\nDone! Converted: {converted}, Skipped: {skipped}, Failed: {failed}")


def main() -> None:
    """Parse CLI flags and run the Markdown conversion pipeline.

    Layman:
        Entry point when running this script from the command line.

    Technical:
        Configures `argparse` with `--overwrite` and delegates to `convert_all()`.
    """
    parser = argparse.ArgumentParser(
        description="Convert SEC 10-K HTML filings to Markdown using Docling."
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Re-convert files even if the target .md file already exists.",
    )
    args = parser.parse_args()
    convert_all(overwrite=args.overwrite)


if __name__ == "__main__":
    main()
