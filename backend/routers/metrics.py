"""backend/routers/metrics.py — GET /api/metrics"""

import os
from datetime import datetime, timezone

from fastapi import APIRouter
from backend.schemas import MetricsSummary, MonitoringAlert
from shared.database import query

router = APIRouter()

WATCH_SYMBOLS = [s.strip() for s in os.getenv("WATCH_SYMBOLS", "AAPL,MSFT,GOOGL,AMZN,TSLA").split(",")]


@router.get("/metrics", response_model=MetricsSummary)
def get_metrics():
    pred_rows = query(
        "SELECT direction, confidence FROM predictions "
        "ORDER BY predicted_at DESC LIMIT 500"
    )
    total   = len(pred_rows)
    up      = sum(1 for r in pred_rows if r["direction"] == "UP")
    down    = total - up
    avg_conf = round(sum(r["confidence"] for r in pred_rows) / total, 4) if total else 0.0

    alert_rows  = query("SELECT severity FROM monitoring_alerts")
    high_alerts = sum(1 for r in alert_rows if r["severity"] == "HIGH")

    # Only include symbols that actually have predictions
    active_symbols = [
        s["symbol"] for s in query(
            "SELECT DISTINCT symbol FROM predictions ORDER BY symbol"
        )
    ]

    last_pred = query("SELECT predicted_at FROM predictions ORDER BY predicted_at DESC LIMIT 1")
    last_updated = last_pred[0]["predicted_at"] if last_pred else None

    return MetricsSummary(
        total_predictions=total,
        up_count=up,
        down_count=down,
        up_pct=round(up / total * 100, 1) if total else 0.0,
        avg_confidence=avg_conf,
        total_alerts=len(alert_rows),
        high_alerts=high_alerts,
        symbols_tracked=active_symbols or WATCH_SYMBOLS,
        last_updated=last_updated,
    )


@router.get("/alerts", response_model=list[MonitoringAlert])
def get_alerts(limit: int = 20):
    rows = query(
        "SELECT id, alert_type, symbol, message, severity, created_at "
        "FROM monitoring_alerts ORDER BY created_at DESC LIMIT ?",
        (limit,),
    )
    return rows
