"""
streaming/consumers/monitor_consumer.py
─────────────────────────────────────────
Phase 8 — Model monitoring.

Subscribes to prediction-topic.
For each prediction:
  1. Passes it to DriftDetector
  2. DriftDetector checks for direction drift, confidence collapse, sentiment spike
  3. Alerts are written to SQLite monitoring_alerts table

Run: python -m streaming.consumers.monitor_consumer
"""

import os
import sys

from dotenv import load_dotenv
from loguru import logger

from streaming.consumers.base_consumer import BaseConsumer
from ml.monitoring.drift_detector import DriftDetector
from shared.database import init_db

load_dotenv()

logger.remove()
logger.add(sys.stderr, level=os.getenv("LOG_LEVEL", "INFO"),
           format="<green>{time:HH:mm:ss}</green> | <level>{level:<8}</level> | {message}")

PREDICTION_TOPIC = os.getenv("KAFKA_PREDICTION_TOPIC", "prediction-topic")

detector = DriftDetector()
_counts: dict[str, int] = {}


def handle_prediction(topic: str, msg: dict) -> None:
    """
    Process one prediction from prediction-topic.
    msg keys: symbol, direction, confidence, sentiment_score, predicted_at
    """
    symbol     = msg.get("symbol",          "UNKNOWN")
    direction  = msg.get("direction",       "UNKNOWN")
    confidence = float(msg.get("confidence",      0.0))
    sentiment  = float(msg.get("sentiment_score", 0.0))

    # Track counts for logging
    _counts[symbol] = _counts.get(symbol, 0) + 1

    # Run drift / anomaly checks
    alerts = detector.update(symbol, direction, confidence, sentiment)

    if alerts:
        for alert in alerts:
            logger.warning(f"[MONITOR] {alert['severity']} | {alert['message']}")
    else:
        logger.debug(
            f"[{symbol}] #{_counts[symbol]} | {direction} | "
            f"conf={confidence:.3f} | sentiment={sentiment:+.3f}"
        )


if __name__ == "__main__":
    init_db()
    logger.info("Monitor consumer starting…")
    consumer = BaseConsumer(
        topics=[PREDICTION_TOPIC],
        group_id="monitor-consumer-group",
    )
    consumer.run(handle_prediction)
