import React from "react";
import { AlertTriangle, Info, XCircle, CheckCircle } from "lucide-react";

const icons = {
  HIGH:   <XCircle    size={14} className="shrink-0" />,
  MEDIUM: <AlertTriangle size={14} className="shrink-0" />,
  LOW:    <Info       size={14} className="shrink-0" />,
};

const styles = {
  HIGH:   "bg-red-950    border-red-700    text-red-300",
  MEDIUM: "bg-amber-950  border-amber-700  text-amber-300",
  LOW:    "bg-blue-950   border-blue-700   text-blue-300",
};

export default function AlertBanner({ alerts = [] }) {
  if (!alerts.length) {
    return (
      <div className="card flex items-center gap-2 text-emerald-400 text-sm">
        <CheckCircle size={16} />
        <span>No monitoring alerts — model behaviour is normal.</span>
      </div>
    );
  }

  return (
    <div className="card flex flex-col gap-2">
      <h2 className="text-sm font-medium text-gray-300 mb-1">Monitoring Alerts</h2>
      <ul className="flex flex-col gap-2">
        {alerts.slice(0, 5).map((alert, i) => (
          <li
            key={alert.id ?? i}
            className={`flex items-start gap-2 border rounded-lg px-3 py-2 text-xs ${styles[alert.severity] ?? styles.LOW}`}
          >
            {icons[alert.severity] ?? icons.LOW}
            <span className="flex-1">{alert.message}</span>
            <span className="text-gray-500 shrink-0 text-xs">
              {alert.created_at
                ? new Date(alert.created_at).toLocaleTimeString()
                : ""}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}
