"""Extract and normalize Markdown tables into structured `DocumentTable` payloads."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

_TABLE_LINE_RE = re.compile(r"^\s*\|.*\|\s*$")
_SEPARATOR_RE = re.compile(r"^\s*\|[\s:\-\|]+\|\s*$")
_UNITS_RE = re.compile(
    r"\b(in\s+(?:millions|billions|thousands|crores|lakhs)(?:,\s*except\s+[^\n\)]+)?|dollars\s+in\s+(?:millions|billions|thousands))\b",
    re.IGNORECASE,
)


@dataclass(slots=True)
class ExtractedTable:
    table_index: int
    title: str | None
    units: str | None
    markdown: str
    table_data: dict[str, Any]


def _parse_row(line: str) -> list[str]:
    stripped = line.strip()
    stripped = stripped.removeprefix("|")
    stripped = stripped.removesuffix("|")
    return [cell.strip() for cell in stripped.split("|")]


def extract_markdown_tables(text: str, start_index: int = 0) -> list[ExtractedTable]:
    """Scan Markdown text for pipe-delimited tables and return structured records."""
    lines = text.splitlines()
    tables: list[ExtractedTable] = []
    i = 0
    idx = start_index

    while i < len(lines):
        if not _TABLE_LINE_RE.match(lines[i]):
            i += 1
            continue

        block_start = i
        block_lines: list[str] = []
        while i < len(lines) and _TABLE_LINE_RE.match(lines[i]):
            block_lines.append(lines[i])
            i += 1

        # Need at least header + separator + 1 data row
        if len(block_lines) < 3 or not _SEPARATOR_RE.match(block_lines[1]):
            continue

        title: str | None = None
        units: str | None = None
        # Look up to 3 non-empty lines above the table for title / units
        lookback = [ln.strip() for ln in lines[max(0, block_start - 3) : block_start] if ln.strip()]
        if lookback:
            for ln in reversed(lookback):
                m = _UNITS_RE.search(ln)
                if m and units is None:
                    units = m.group(1).strip()
                elif title is None and not ln.startswith("|"):
                    title = ln.lstrip("#").strip()[:240]

        rows_payload: list[dict[str, Any]] = []
        for row_idx, raw_line in enumerate(block_lines):
            if row_idx == 1 and _SEPARATOR_RE.match(raw_line):
                continue
            cells = _parse_row(raw_line)
            rows_payload.append({"cells": [{"text": c} for c in cells]})

        tables.append(
            ExtractedTable(
                table_index=idx,
                title=title,
                units=units,
                markdown="\n".join(block_lines),
                table_data={"rows": rows_payload},
            )
        )
        idx += 1

    return tables
