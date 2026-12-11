interface DataSourceFilterProps {
  market: string;
  ticker: string;
  onMarketChange: (market: string) => void;
  onTickerChange: (ticker: string) => void;
}

const US_TICKERS = ['AAPL', 'MSFT', 'NVDA', 'AMZN', 'GOOGL'];
const INDIA_TICKERS = ['RELIANCE', 'TCS', 'INFY', 'HDFCBANK'];

export function DataSourceFilter({
  market,
  ticker,
  onMarketChange,
  onTickerChange,
}: DataSourceFilterProps) {
  const tickers =
    market === 'US'
      ? US_TICKERS
      : market === 'India'
        ? INDIA_TICKERS
        : [...US_TICKERS, ...INDIA_TICKERS];

  return (
    <div className="flex flex-wrap items-center gap-2 text-xs">
      <select
        value={market}
        onChange={(e) => {
          onMarketChange(e.target.value);
          onTickerChange('');
        }}
        className="rounded-lg border border-stone-200 bg-white px-2.5 py-1 text-xs text-stone-700 focus:border-stone-400 focus:outline-none"
        aria-label="Filter by market"
      >
        <option value="">All Markets</option>
        <option value="US">US (SEC 10-K)</option>
        <option value="India">India (BSE/NSE)</option>
      </select>

      <select
        value={ticker}
        onChange={(e) => onTickerChange(e.target.value)}
        className="rounded-lg border border-stone-200 bg-white px-2.5 py-1 text-xs text-stone-700 focus:border-stone-400 focus:outline-none"
        aria-label="Filter by company"
      >
        <option value="">All Companies</option>
        {tickers.map((t) => (
          <option key={t} value={t}>
            {t}
          </option>
        ))}
      </select>
    </div>
  );
}
