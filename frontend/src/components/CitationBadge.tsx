import type { CitationRecord } from '../lib/api';

interface CitationBadgeProps {
  citation: CitationRecord;
  index: number;
  onSelect: (citation: CitationRecord) => void;
}

export function CitationBadge({ citation, index, onSelect }: CitationBadgeProps) {
  const metaParts = [
    citation.ticker ?? 'Filing',
    citation.filing_type ?? '10-K',
    citation.fiscal_year ? `FY${citation.fiscal_year}` : null,
    citation.section ?? null,
  ].filter(Boolean);

  return (
    <button
      type="button"
      onClick={() => onSelect(citation)}
      className="flex w-full items-center justify-between rounded-lg border border-stone-200 bg-white px-3 py-2 text-left text-xs text-stone-700 shadow-2xs transition hover:border-stone-400 hover:bg-stone-50"
      title={citation.quote ?? 'View source passage'}
    >
      <div className="flex items-center gap-2.5 truncate">
        <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded border border-stone-200 bg-stone-50 text-[11px] font-semibold text-stone-600">
          {index + 1}
        </span>
        <span className="truncate font-medium text-stone-800">
          {metaParts.join(' · ')}
        </span>
      </div>
      {citation.page_number && (
        <span className="ml-3 shrink-0 text-[11px] text-stone-400">
          p. {citation.page_number}
        </span>
      )}
    </button>
  );
}
