import { useEffect, useMemo } from 'react';
import { X } from 'lucide-react';
import type { CitationRecord } from '../lib/api';

interface SourceDrawerProps {
  citation: CitationRecord | null;
  onClose: () => void;
}

interface ParsedTable {
  headers: string[];
  rows: string[][];
}

function extractMarkdownTable(text?: string | null): ParsedTable | null {
  if (!text) return null;
  const lines = text.split('\n');
  const tableLines: string[] = [];
  let inTable = false;

  for (const line of lines) {
    const trimmed = line.trim();
    if (trimmed.startsWith('|') && trimmed.endsWith('|')) {
      tableLines.push(trimmed);
      inTable = true;
    } else if (inTable) {
      break;
    }
  }

  if (tableLines.length < 3) return null;
  if (!/^\|[\s:\-|]+\|$/.test(tableLines[1])) return null;

  const parseCells = (row: string) =>
    row
      .slice(1, -1)
      .split('|')
      .map((c) => c.trim());

  const headers = parseCells(tableLines[0]);
  const rows = tableLines.slice(2).map(parseCells);
  return { headers, rows };
}

export function SourceDrawer({ citation, onClose }: SourceDrawerProps) {
  useEffect(() => {
    if (!citation) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [citation, onClose]);

  const parsedTable = useMemo(
    () => extractMarkdownTable(citation?.chunk_text),
    [citation?.chunk_text]
  );

  if (!citation) return null;

  return (
    <div className="fixed inset-0 z-50 flex justify-end">
      <div
        className="fixed inset-0 bg-black/30 backdrop-blur-[1px]"
        onClick={onClose}
        aria-hidden="true"
      />
      <aside className="relative z-10 flex h-dvh w-full sm:max-w-lg flex-col border-l border-stone-200 bg-white shadow-xl">
        {/* Header */}
        <div className="flex items-start justify-between border-b border-stone-200 px-5 py-4">
          <div className="min-w-0 pr-2 space-y-1.5">
            <h3 className="truncate text-base font-semibold text-stone-900">
              {citation.ticker ?? 'SEC Filing'}
            </h3>
            <div className="flex flex-wrap items-center gap-1.5">
              {citation.ticker && (
                <span className="rounded bg-stone-100 px-2 py-0.5 text-[11px] font-medium text-stone-700">
                  {citation.ticker}
                </span>
              )}
              <span className="rounded bg-stone-100 px-2 py-0.5 text-[11px] font-medium text-stone-700">
                {citation.filing_type ?? '10-K'}
              </span>
              {citation.fiscal_year && (
                <span className="rounded bg-stone-100 px-2 py-0.5 text-[11px] font-medium text-stone-700">
                  FY{citation.fiscal_year}
                </span>
              )}
              {citation.page_number && (
                <span className="text-[11px] text-stone-500">
                  p. {citation.page_number}
                </span>
              )}
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close source drawer"
            className="rounded-lg p-1.5 text-stone-500 hover:bg-stone-100 hover:text-stone-800"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Body */}
        <div className="flex-1 space-y-4 overflow-y-auto p-5">
          <div>
            <p className="text-[10px] font-semibold uppercase tracking-widest text-stone-400">
              Source Context
            </p>
            <p className="mt-0.5 text-xs text-stone-500">
              {citation.section ?? 'Cited passage and structured table context.'}
            </p>
          </div>

          {parsedTable && (
            <div className="rounded-xl border border-stone-200 bg-white p-3.5 shadow-2xs">
              <div className="mb-2.5 flex items-center gap-2">
                <span className="rounded bg-stone-100 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-stone-700">
                  Normalized Table
                </span>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full border-collapse text-left text-xs">
                  <thead>
                    <tr className="border-b border-stone-200 text-stone-500">
                      {parsedTable.headers.map((h, i) => (
                        <th key={i} className="py-1.5 pr-3 font-medium">
                          {h}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-stone-100 text-stone-800">
                    {parsedTable.rows.map((row, rIdx) => (
                      <tr key={rIdx}>
                        {row.map((cell, cIdx) => (
                          <td key={cIdx} className="py-1.5 pr-3">
                            {cell}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {citation.quote && (
            <div className="rounded-xl border border-amber-200 bg-amber-50/70 p-3.5">
              <span className="inline-block rounded bg-amber-100 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-amber-900">
                Cited Quote
              </span>
              <p className="mt-2 text-xs italic leading-relaxed text-amber-950">
                "{citation.quote}"
              </p>
            </div>
          )}

          <div className="rounded-xl border border-stone-200 bg-stone-50/70 p-3.5">
            <div className="mb-2 flex items-center justify-between">
              <span className="rounded bg-stone-900 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-white">
                Cited Passage
              </span>
              {citation.page_number && (
                <span className="text-[11px] text-stone-500">
                  Page {citation.page_number}
                </span>
              )}
            </div>
            <div className="whitespace-pre-wrap text-xs leading-relaxed text-stone-800">
              {citation.chunk_text ?? 'Full passage text unavailable.'}
            </div>
          </div>
        </div>
      </aside>
    </div>
  );
}
