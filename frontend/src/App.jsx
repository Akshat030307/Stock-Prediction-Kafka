import React, { useState, useCallback } from "react";
import { RefreshCw, Activity } from "lucide-react";

import { usePolling }        from "./hooks/usePolling.js";
import {
  fetchStocks, fetchNews, fetchSentiment,
  fetchLatestPrediction, fetchMetrics, fetchAlerts,
} from "./api/client.js";

import StockChart       from "./components/StockChart.jsx";
import SentimentChart   from "./components/SentimentChart.jsx";
import PredictionCard   from "./components/PredictionCard.jsx";
import NewsFeed         from "./components/NewsFeed.jsx";
import AlertBanner      from "./components/AlertBanner.jsx";
import StatCard         from "./components/StatCard.jsx";

const SYMBOLS  = ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA"];
const INTERVAL = 5000; // poll every 5 s

export default function App() {
  const [symbol, setSymbol] = useState("AAPL");

  // Create stable fetch functions keyed by symbol
  const getStocks     = useCallback(() => fetchStocks(symbol, 100),    [symbol]);
  const getNews       = useCallback(() => fetchNews(symbol, 20),       [symbol]);
  const getSentiment  = useCallback(() => fetchSentiment(symbol, 50),  [symbol]);
  const getPrediction = useCallback(() => fetchLatestPrediction(symbol),[symbol]);
  const getMetrics    = useCallback(() => fetchMetrics(),               []);
  const getAlerts     = useCallback(() => fetchAlerts(10),             []);

  const { data: stocks,     loading: lStocks  } = usePolling(getStocks,     INTERVAL, [symbol]);
  const { data: news                           } = usePolling(getNews,      INTERVAL, [symbol]);
  const { data: sentiments                     } = usePolling(getSentiment, INTERVAL, [symbol]);
  const { data: prediction, loading: lPred    } = usePolling(getPrediction, INTERVAL, [symbol]);
  const { data: metrics                        } = usePolling(getMetrics,   INTERVAL, []);
  const { data: alerts                         } = usePolling(getAlerts,    INTERVAL, []);

  // Pull latest close from most recent stock bar
  const latestClose = stocks?.slice(-1)?.[0]?.close;
  const latestChange = stocks?.slice(-1)?.[0]?.pct_change;

  return (
    <div className="min-h-screen bg-gray-900 text-gray-100">

      {/* ── Header ───────────────────────────────────────────────────── */}
      <header className="border-b border-gray-800 px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Activity className="text-emerald-400" size={22} />
          <span className="font-semibold text-white text-lg tracking-tight">
            Stock Prediction
          </span>
          <span className="text-gray-600 text-sm hidden sm:block">
            · Real-time ML Dashboard
          </span>
        </div>

        {/* Symbol selector */}
        <div className="flex items-center gap-2">
          {SYMBOLS.map(s => (
            <button
              key={s}
              onClick={() => setSymbol(s)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
                symbol === s
                  ? "bg-emerald-700 text-white"
                  : "bg-gray-800 text-gray-400 hover:bg-gray-700 hover:text-white"
              }`}
            >
              {s}
            </button>
          ))}
        </div>
      </header>

      {/* ── Main content ─────────────────────────────────────────────── */}
      <main className="p-6 flex flex-col gap-5 max-w-screen-xl mx-auto">

        {/* Row 1 — Stat cards */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          <StatCard
            label="Last Close"
            value={latestClose != null ? `$${latestClose.toFixed(2)}` : "—"}
            sub={symbol}
            color={latestChange >= 0 ? "text-emerald-400" : "text-red-400"}
          />
          <StatCard
            label="Change"
            value={latestChange != null
              ? `${latestChange >= 0 ? "+" : ""}${latestChange.toFixed(2)}%`
              : "—"}
            sub="vs prev bar"
            color={latestChange >= 0 ? "text-emerald-400" : "text-red-400"}
          />
          <StatCard
            label="Predictions today"
            value={metrics?.total_predictions ?? "—"}
            sub={`${metrics?.up_pct ?? 0}% UP`}
          />
          <StatCard
            label="Avg confidence"
            value={metrics?.avg_confidence
              ? `${(metrics.avg_confidence * 100).toFixed(1)}%`
              : "—"}
            sub={`${metrics?.high_alerts ?? 0} high alerts`}
            color={
              (metrics?.avg_confidence ?? 0) > 0.65
                ? "text-emerald-400"
                : "text-amber-400"
            }
          />
        </div>

        {/* Row 2 — Price chart + Prediction card */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          <div className="lg:col-span-2">
            <StockChart data={stocks ?? []} symbol={symbol} />
          </div>
          <PredictionCard prediction={prediction} loading={lPred} />
        </div>

        {/* Row 3 — Sentiment chart + News feed */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <SentimentChart data={sentiments ?? []} symbol={symbol} />
          <NewsFeed articles={news ?? []} sentiments={sentiments ?? []} />
        </div>

        {/* Row 4 — Alerts */}
        <AlertBanner alerts={alerts ?? []} />

      </main>

      {/* ── Footer ───────────────────────────────────────────────────── */}
      <footer className="border-t border-gray-800 px-6 py-3 text-xs text-gray-600 flex items-center gap-2">
        <RefreshCw size={11} />
        Auto-refreshing every {INTERVAL / 1000}s · Data from yfinance + NewsAPI
      </footer>
    </div>
  );
}
