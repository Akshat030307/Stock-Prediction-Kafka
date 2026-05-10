import React from "react";
import {
  ResponsiveContainer, AreaChart, Area,
  XAxis, YAxis, CartesianGrid, Tooltip, ReferenceLine,
} from "recharts";

const fmt = (iso) => {
  if (!iso) return "";
  const d = new Date(iso);
  return `${d.getHours().toString().padStart(2,"0")}:${d.getMinutes().toString().padStart(2,"0")}`;
};

const CustomTooltip = ({ active, payload }) => {
  if (!active || !payload?.length) return null;
  const v = payload[0].value;
  const color = v >= 0 ? "#10b981" : "#ef4444";
  return (
    <div className="bg-gray-900 border border-gray-700 rounded-lg p-3 text-xs shadow-xl">
      <p className="text-gray-400 mb-1">{payload[0].payload.time}</p>
      <p style={{ color }}>
        Sentiment: {v >= 0 ? "+" : ""}{v?.toFixed(3)}
      </p>
      <p className="text-gray-500">{payload[0].payload.label}</p>
    </div>
  );
};

export default function SentimentChart({ data = [], symbol }) {
  const chartData = data.map(s => ({
    time:  fmt(s.scored_at),
    score: parseFloat(s.score?.toFixed(3) ?? 0),
    label: s.label,
  }));

  if (!chartData.length) {
    return (
      <div className="card h-52 flex items-center justify-center text-gray-500 text-sm">
        Waiting for sentiment data…
      </div>
    );
  }

  return (
    <div className="card">
      <h2 className="text-sm font-medium text-gray-300 mb-4">
        {symbol} — Sentiment Trend
      </h2>
      <ResponsiveContainer width="100%" height={180}>
        <AreaChart data={chartData} margin={{ top: 4, right: 8, left: 0, bottom: 0 }}>
          <defs>
            <linearGradient id="sentGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%"  stopColor="#10b981" stopOpacity={0.3} />
              <stop offset="95%" stopColor="#10b981" stopOpacity={0.0} />
            </linearGradient>
            <linearGradient id="sentGradNeg" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%"  stopColor="#ef4444" stopOpacity={0.3} />
              <stop offset="95%" stopColor="#ef4444" stopOpacity={0.0} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
          <XAxis dataKey="time" tick={{ fontSize: 11, fill: "#9ca3af" }} interval="preserveStartEnd" />
          <YAxis domain={[-1, 1]} tick={{ fontSize: 11, fill: "#9ca3af" }} tickFormatter={v => v.toFixed(1)} width={36} />
          <ReferenceLine y={0} stroke="#6b7280" strokeDasharray="4 2" />
          <Tooltip content={<CustomTooltip />} />
          <Area
            type="monotone"
            dataKey="score"
            stroke="#10b981"
            strokeWidth={1.5}
            fill="url(#sentGrad)"
            dot={false}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
