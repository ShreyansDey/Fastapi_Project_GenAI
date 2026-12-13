import { useState } from 'react';
import { Download, Printer, X, Loader2 } from 'lucide-react';
import { env } from '@/lib/env';
import { supabase } from '@/lib/supabase';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { FormattedMessage } from '@/components/chat/FormattedMessage';

const AVAILABLE_TICKERS = ['AAPL', 'MSFT', 'NVDA', 'AMZN', 'GOOGL'] as const;

interface ComparisonModalProps {
  open: boolean;
  onClose: () => void;
  threadId?: string | null;
  onEnsureThread?: () => Promise<string>;
}

interface TickerResult {
  ticker: string;
  answer: string;
  loading: boolean;
  error?: string;
}

export function ComparisonModal({
  open,
  onClose,
  threadId,
  onEnsureThread,
}: ComparisonModalProps) {
  const [selectedTickers, setSelectedTickers] = useState<string[]>(['AAPL', 'MSFT']);
  const [question, setQuestion] = useState('');
  const [results, setResults] = useState<TickerResult[]>([]);
  const [isRunning, setIsRunning] = useState(false);

  if (!open) return null;

  const toggleTicker = (ticker: string) => {
    setSelectedTickers((prev) =>
      prev.includes(ticker)
        ? prev.filter((t) => t !== ticker)
        : prev.length < 3
          ? [...prev, ticker]
          : prev
    );
  };

  const runComparison = async () => {
    const q = question.trim();
    if (!q || selectedTickers.length < 2 || isRunning) return;

    let activeThreadId = threadId;
    if (!activeThreadId && onEnsureThread) {
      activeThreadId = await onEnsureThread();
    }
    if (!activeThreadId) return;

    setIsRunning(true);
    setResults(selectedTickers.map((t) => ({ ticker: t, answer: '', loading: true })));

    const { session } = (await supabase.auth.getSession()).data;
    const token = session?.access_token;

    await Promise.all(
      selectedTickers.map(async (ticker) => {
        try {
          const response = await fetch(
            `${env.API_BASE_URL.replace(/\/$/, '')}/chat/stream`,
            {
              method: 'POST',
              headers: {
                'Content-Type': 'application/json',
                ...(token ? { Authorization: `Bearer ${token}` } : {}),
              },
              body: JSON.stringify({
                thread_id: activeThreadId,
                messages: [{ role: 'user', content: `[${ticker} only] ${q}` }],
              }),
            }
          );

          if (!response.ok || !response.body) {
            throw new Error(response.statusText || 'Request failed');
          }

          const reader = response.body.getReader();
          const decoder = new TextDecoder();
          let buffer = '';
          let fullAnswer = '';

          while (true) {
            const { done, value } = await reader.read();
            if (done) break;
            buffer += decoder.decode(value, { stream: true });
            const lines = buffer.split('\n');
            buffer = lines.pop() ?? '';
            for (const line of lines) {
              if (line.startsWith('0:')) {
                try {
                  fullAnswer += JSON.parse(line.slice(2)) as string;
                } catch {
                  // ignore
                }
              }
            }
          }

          setResults((prev) =>
            prev.map((r) =>
              r.ticker === ticker ? { ...r, answer: fullAnswer, loading: false } : r
            )
          );
        } catch (err: unknown) {
          setResults((prev) =>
            prev.map((r) =>
              r.ticker === ticker
                ? {
                    ...r,
                    loading: false,
                    error: err instanceof Error ? err.message : 'Failed',
                  }
                : r
            )
          );
        }
      })
    );

    setIsRunning(false);
  };

  const exportMarkdown = () => {
    const md = [
      `# Competitor Comparison: ${selectedTickers.join(' vs ')}`,
      `**Question:** ${question}`,
      '',
      ...results.flatMap((r) => [`## ${r.ticker}`, r.answer || r.error || '_No response_', '']),
    ].join('\n');

    const blob = new Blob([md], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `comparison-${selectedTickers.join('-')}.md`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4 backdrop-blur-[1px]">
      <div className="flex max-h-[90vh] w-full max-w-5xl flex-col rounded-2xl border border-stone-200 bg-white shadow-2xl">
        <div className="flex items-center justify-between border-b border-stone-200 px-5 py-3.5">
          <div>
            <h2 className="text-base font-semibold text-stone-900">
              Multi-Document Competitor Comparison
            </h2>
            <p className="text-xs text-stone-500">
              Select 2–3 companies to compare side-by-side and export to Markdown or PDF.
            </p>
          </div>
          <div className="flex items-center gap-2">
            {results.length > 0 && !isRunning && (
              <>
                <Button variant="outline" size="sm" onClick={exportMarkdown}>
                  <Download className="mr-1.5 h-3.5 w-3.5" />
                  Export .md
                </Button>
                <Button variant="outline" size="sm" onClick={() => window.print()}>
                  <Printer className="mr-1.5 h-3.5 w-3.5" />
                  Print / PDF
                </Button>
              </>
            )}
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg p-1.5 text-stone-500 hover:bg-stone-100"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>

        <div className="border-b border-stone-200 px-5 py-3 space-y-3">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs font-medium text-stone-600">Companies:</span>
            {AVAILABLE_TICKERS.map((t) => {
              const active = selectedTickers.includes(t);
              return (
                <button
                  key={t}
                  type="button"
                  onClick={() => toggleTicker(t)}
                  className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                    active
                      ? 'bg-stone-900 text-white'
                      : 'bg-stone-100 text-stone-600 hover:bg-stone-200'
                  }`}
                >
                  {t}
                </button>
              );
            })}
          </div>
          <div className="flex gap-2">
            <Input
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="e.g. Compare cloud/AI revenue growth and capital expenditures in FY2024"
              disabled={isRunning}
              onKeyDown={(e) => e.key === 'Enter' && runComparison()}
            />
            <Button
              onClick={runComparison}
              disabled={isRunning || selectedTickers.length < 2 || !question.trim()}
            >
              {isRunning ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Compare'}
            </Button>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-5">
          {results.length === 0 ? (
            <p className="py-12 text-center text-xs text-stone-400">
              Select 2–3 companies above and enter a question to generate a side-by-side comparison.
            </p>
          ) : (
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {results.map((r) => (
                <div
                  key={r.ticker}
                  className="rounded-xl border border-stone-200 bg-stone-50/50 p-4 space-y-2"
                >
                  <div className="flex items-center justify-between border-b border-stone-200 pb-2">
                    <span className="text-sm font-semibold text-stone-900">{r.ticker}</span>
                    {r.loading && <Loader2 className="h-3.5 w-3.5 animate-spin text-stone-400" />}
                  </div>
                  {r.error ? (
                    <p className="text-xs text-red-600">{r.error}</p>
                  ) : r.answer ? (
                    <div className="text-xs text-stone-800 leading-relaxed">
                      <FormattedMessage content={r.answer} />
                    </div>
                  ) : (
                    <p className="text-xs text-stone-400">Analyzing {r.ticker} filings...</p>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
