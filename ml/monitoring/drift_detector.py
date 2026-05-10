"""
ml/monitoring/drift_detector.py
─────────────────────────────────
Simple model-behaviour monitoring.

Checks performed:
  1. Prediction-ratio drift  — alert if UP% in last N predictions
     exceeds DRIFT_THRESHOLD (e.g. 75%). Suggests the model is
     always predicting one class.
  2. Confidence collapse     — alert if average confidence drops
     below 0.55 (barely better than random).
  3. Sentiment spike         — alert if average sentiment for a symbol
     jumps > 0.5 in absolute value over 3 consecutive readings.

All alerts are written to monitoring_alerts in SQLite.
"""

from __future__ import annotations

import os
from collections import deque
from datetime import datetime, timezone
from typing import DefaultDict

from dotenv import load_dotenv
from loguru import logger

from shared.database import insert_alert

load_dotenv()

DRIFT_WINDOW    = int(os.getenv("DRIFT_WINDOW",    "50"))
DRIFT_THRESHOLD = float(os.getenv("DRIFT_THRESHOLD", "0.75"))
CONFIDENCE_FLOOR = 0.55


class DriftDetector:
    """
    Stateful detector — call update() with each new prediction.
    Maintains a rolling window per symbol.
    """

    def __init__(self):
        # per-symbol circular buffers
        self._directions:  DefaultDict[str, deque] = DefaultDict(lambda: deque(maxlen=DRIFT_WINDOW))
        self._confidences: DefaultDict[str, deque] = DefaultDict(lambda: deque(maxlen=DRIFT_WINDOW))
        self._sentiments:  DefaultDict[str, deque] = DefaultDict(lambda: deque(maxlen=10))

    def update(self, symbol: str, direction: str, confidence: float,
               sentiment: float) -> list[dict]:
        """
        Process one new prediction. Returns list of alerts fired (may be empty).
        """
        self._directions[symbol].append(1 if direction == "UP" else 0)
        self._confidences[symbol].append(confidence)
        self._sentiments[symbol].append(sentiment)

        alerts = []
        alerts.extend(self._check_direction_drift(symbol))
        alerts.extend(self._check_confidence_collapse(symbol))
        alerts.extend(self._check_sentiment_spike(symbol))

        for alert in alerts:
            insert_alert(alert)
            logger.warning(f"[ALERT] {alert['severity']} | {alert['message']}")

        return alerts

    # ── Checks ────────────────────────────────────────────────────────────────

    def _check_direction_drift(self, symbol: str) -> list[dict]:
        buf = self._directions[symbol]
        if len(buf) < DRIFT_WINDOW:
            return []

        up_ratio = sum(buf) / len(buf)
        now      = datetime.now(timezone.utc).isoformat()

        if up_ratio > DRIFT_THRESHOLD:
            return [self._make_alert(
                alert_type="DRIFT",
                symbol=symbol,
                message=f"[{symbol}] Direction drift: UP ratio={up_ratio:.0%} "
                        f"over last {DRIFT_WINDOW} predictions "
                        f"(threshold={DRIFT_THRESHOLD:.0%})",
                severity="HIGH",
                created_at=now,
            )]

        if up_ratio < (1 - DRIFT_THRESHOLD):
            return [self._make_alert(
                alert_type="DRIFT",
                symbol=symbol,
                message=f"[{symbol}] Direction drift: DOWN ratio={(1-up_ratio):.0%} "
                        f"over last {DRIFT_WINDOW} predictions",
                severity="HIGH",
                created_at=now,
            )]

        return []

    def _check_confidence_collapse(self, symbol: str) -> list[dict]:
        buf = self._confidences[symbol]
        if len(buf) < 10:
            return []

        avg_conf = sum(list(buf)[-10:]) / 10
        if avg_conf < CONFIDENCE_FLOOR:
            return [self._make_alert(
                alert_type="ANOMALY",
                symbol=symbol,
                message=f"[{symbol}] Confidence collapse: avg={avg_conf:.3f} "
                        f"over last 10 predictions (floor={CONFIDENCE_FLOOR})",
                severity="MEDIUM",
                created_at=datetime.now(timezone.utc).isoformat(),
            )]
        return []

    def _check_sentiment_spike(self, symbol: str) -> list[dict]:
        buf = list(self._sentiments[symbol])
        if len(buf) < 3:
            return []

        recent_avg = sum(buf[-3:]) / 3
        if abs(recent_avg) > 0.7:
            polarity = "positive" if recent_avg > 0 else "negative"
            return [self._make_alert(
                alert_type="ANOMALY",
                symbol=symbol,
                message=f"[{symbol}] Sentiment spike: avg={recent_avg:.3f} ({polarity})",
                severity="LOW",
                created_at=datetime.now(timezone.utc).isoformat(),
            )]
        return []

    @staticmethod
    def _make_alert(**kwargs) -> dict:
        return kwargs
