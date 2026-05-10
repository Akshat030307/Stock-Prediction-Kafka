import React from "react";
import { TrendingUp, TrendingDown, Minus, RefreshCw } from "lucide-react";

const ConfidenceBar = ({ value }) => (
  <div className="w-full bg-gray-700 rounded-full h-2 mt-2">
    <div
      className="h-2 rounded-full transition-all duration-500"
      style={{
        width: `${Math.round(value * 100)}%`,
        background: value > 0.7 ? "#10b981" : value > 0.55 ? "#f59e0b" : "#ef4444",
      }}
    />
  </div>
);

export default function PredictionCard({ prediction, loading }) {
  if (loading) {
    return (
      <div className="card flex items-center justify-center h-44">
        <RefreshCw className="animate-spin text-gray-500" size={20} />
      </div>
    );
  }

  if (!prediction || prediction.direction === "UNKNOWN") {
    return (
      <div className="card h-44 flex flex-col items-center justify-center gap-2 text-gray-500 text-sm">
        <Minus size={28} />
        <p>No prediction yet</p>
        <p className="text-xs text-gray-600">Start the ML pipeline</p>
      </div>
    );
  }

  const isUp       = prediction.direction === "UP";
  const Icon       = isUp ? TrendingUp : TrendingDown;
  const color      = isUp ? "text-emerald-400" : "text-red-400";
  const bgColor    = isUp ? "bg-emerald-900/30" : "bg-red-900/30";
  const borderColor = isUp ? "border-emerald-700" : "border-red-700";
  const confPct    = Math.round((prediction.confidence ?? 0) * 100);
  const sentScore  = prediction.sentiment_score ?? 0;

  return (
    <div className={`card border ${borderColor} flex flex-col gap-3`}>
      <p className="stat-label">Next-bar Prediction</p>

      <div className={`flex items-center gap-3 p-3 rounded-lg ${bgColor}`}>
        <Icon className={`${color} shrink-0`} size={32} />
        <div>
          <p className={`text-3xl font-bold ${color}`}>{prediction.direction}</p>
          <p className="text-xs text-gray-400">
            ${prediction.close_price?.toFixed(2) ?? "—"} last close
          </p>
        </div>
      </div>

      <div>
        <div className="flex justify-between text-xs text-gray-400">
          <span>Confidence</span>
          <span className={confPct > 70 ? "text-emerald-400" : "text-amber-400"}>
            {confPct}%
          </span>
        </div>
        <ConfidenceBar value={prediction.confidence ?? 0} />
      </div>

      <div className="flex justify-between text-xs">
        <span className="text-gray-400">Sentiment signal</span>
        <span className={sentScore >= 0 ? "text-emerald-400" : "text-red-400"}>
          {sentScore >= 0 ? "+" : ""}{sentScore.toFixed(3)}
        </span>
      </div>

      {prediction.predicted_at && (
        <p className="text-xs text-gray-600 text-right">
          {new Date(prediction.predicted_at).toLocaleTimeString()}
        </p>
      )}
    </div>
  );
}
