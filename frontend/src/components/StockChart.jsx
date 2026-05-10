import React from "react";
import {
  ResponsiveContainer, ComposedChart, Line, Bar,
  XAxis, YAxis, CartesianGrid, Tooltip, Legend,
} from "recharts";

const fmt = (iso) => {
  if (!iso) return "";
  const d = new Date(iso);
  return `${d.getHours().toString().padStart(2,"0")}:${d.getMinutes().toString().padStart(2,"0")}`;
};

const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null;
  return (
    <div className="bg-gray-900 border border-gray-700 rounded-lg p-3 text-xs shadow-xl">
      <p className="text-gray-400 mb-1">{label}</p>
      {payload.map(p => (
        <p key={p.dataKey} style={{ color: p.color }}>
          {p.name}: {typeof p.value === "number" ? p.value.toFixed(2) : p.value}
        </p>
      ))}
    </div>
  );
};

export default function StockChart({ data = [], symbol }) {
  const chartData = data.map(bar => ({
    time:   fmt(bar.bar_time || bar.timestamp),
    close:  bar.close,
    volume: Math.round(bar.volume / 1000), // thousands
    change: bar.pct_change,
  }));

  if (!chartData.length) {
    return (
      <div className="card h-72 flex items-center justify-center text-gray-500 text-sm">
        Waiting for stock data…
      </div>
    );
  }

  const domain = (() => {
    const closes = chartData.map(d => d.close).filter(Boolean);
    const min = Math.min(...closes);
    const max = Math.max(...closes);
    const pad = (max - min) * 0.1 || 1;
    return [+(min - pad).toFixed(2), +(max + pad).toFixed(2)];
  })();

  return (
    <div className="card">
      <h2 className="text-sm font-medium text-gray-300 mb-4">
        {symbol} — Price &amp; Volume
      </h2>
      <ResponsiveContainer width="100%" height={260}>
        <ComposedChart data={chartData} margin={{ top: 4, right: 8, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
          <XAxis
            dataKey="time"
            tick={{ fontSize: 11, fill: "#9ca3af" }}
            interval="preserveStartEnd"
          />
          <YAxis
            yAxisId="price"
            domain={domain}
            tick={{ fontSize: 11, fill: "#9ca3af" }}
            tickFormatter={v => `$${v}`}
            width={60}
          />
          <YAxis
            yAxisId="vol"
            orientation="right"
            tick={{ fontSize: 11, fill: "#6b7280" }}
            tickFormatter={v => `${v}k`}
            width={44}
          />
          <Tooltip content={<CustomTooltip />} />
          <Legend
            wrapperStyle={{ fontSize: 11, paddingTop: 8, color: "#9ca3af" }}
          />
          <Bar
            yAxisId="vol"
            dataKey="volume"
            name="Volume (k)"
            fill="#1d4ed8"
            opacity={0.4}
            radius={[2, 2, 0, 0]}
          />
          <Line
            yAxisId="price"
            type="monotone"
            dataKey="close"
            name="Close"
            stroke="#10b981"
            strokeWidth={2}
            dot={false}
            activeDot={{ r: 4, fill: "#10b981" }}
          />
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}
