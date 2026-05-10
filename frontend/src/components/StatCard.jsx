import React from "react";

export default function StatCard({ label, value, sub, color = "text-white" }) {
  return (
    <div className="card flex flex-col gap-1">
      <p className="stat-label">{label}</p>
      <p className={`stat-value ${color}`}>{value ?? "—"}</p>
      {sub && <p className="text-xs text-gray-500">{sub}</p>}
    </div>
  );
}
