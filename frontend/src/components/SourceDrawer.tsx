import { useEffect } from 'react';
import { X } from 'lucide-react';
import type { CitationRecord } from '../lib/api';

interface SourceDrawerProps {
  citation: CitationRecord | null;
  onClose: () => void;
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

  if (!citation) return null;

  return (
    <div className="fixed inset-0 z-50 flex justify-end">
      <div
        className="fixed inset-0 bg-black/30 backdrop-blur-[1px]"
        onClick={onClose}
        aria-hidden="true"
      />
      <aside className="relative z-10 flex h-dvh w-full sm:max-w-md flex-col border-l border-stone-200 bg-white shadow-xl">
        <div className="flex items-center justify-between border-b border-stone-200 px-4 py-3">
          <div className="min-w-0 pr-2">
            <h3 className="truncate text-sm font-semibold text-stone-900">
              {citation.ticker ?? 'SEC Filing'} {citation.fiscal_year ? `FY${citation.fiscal_year}` : ''}{' '}
              {citation.filing_type ?? '10-K'}
            </h3>
            <p className="truncate text-xs text-stone-500">
              {[
                citation.section,
                citation.page_number ? `Page ${citation.page_number}` : null,
              ]
                .filter(Boolean)
                .join(' · ') || 'Source Excerpt'}
            </p>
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

        <div className="flex-1 space-y-4 overflow-y-auto p-4">
          {citation.quote && (
            <div className="rounded-lg border border-amber-200 bg-amber-50 p-3">
              <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-amber-800">
                Cited Quote
              </p>
              <p className="text-sm italic text-amber-950">"{citation.quote}"</p>
            </div>
          )}

          <div>
            <p className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-stone-500">
              Full Filing Passage
            </p>
            <div className="whitespace-pre-wrap rounded-lg border border-stone-200 bg-stone-50 p-3 text-sm leading-relaxed text-stone-800">
              {citation.chunk_text ?? 'Full passage text unavailable.'}
            </div>
          </div>
        </div>
      </aside>
    </div>
  );
}
