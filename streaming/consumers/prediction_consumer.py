"""
streaming/consumers/prediction_consumer.py
────────────────────────────────────────────
Phase 7 — Real-time prediction pipeline.

Subscribes to stock-topic.
For each bar:
  1. Load last 30 price bars from SQLite for this symbol
  2. Load last 10 sentiment scores for this symbol
  3. Compute feature vector (Phase 5)
  4. Run XGBoost inference (Phase 6)
  5. Publish result to prediction-topic (Kafka)
  6. Write result to SQLite predictions table

Run: python -m streaming.consumers.prediction_consumer
"""

import json
import os
import sys
from datetime import datetime, timezone

from dotenv import load_dotenv
from loguru import logger

from streaming.consumers.base_consumer import BaseConsumer
from streaming.producers.base_producer import BaseProducer
from ml.features.feature_engineering import compute_features
from ml.model.predict import predict
from shared.database import init_db, insert_prediction, query

load_dotenv()

logger.remove()
logger.add(sys.stderr, level=os.getenv("LOG_LEVEL", "INFO"),
           format="<green>{time:HH:mm:ss}</green> | <level>{level:<8}</level> | {message}")

KAFKA_BOOTSTRAP    = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
STOCK_TOPIC        = os.getenv("KAFKA_STOCK_TOPIC",       "stock-topic")
PREDICTION_TOPIC   = os.getenv("KAFKA_PREDICTION_TOPIC",  "prediction-topic")

# Internal producer to publish predictions
_producer = None


def _get_producer() -> BaseProducer:
    global _producer
    if _producer is None:
        _producer = BaseProducer(KAFKA_BOOTSTRAP)
    return _producer


def _load_price_history(symbol: str, n: int = 30) -> list[dict]:
    """Fetch the last n stock bars for a symbol from SQLite."""
    rows = query(
        "SELECT close, volume FROM stock_prices "
        "WHERE symbol=? ORDER BY bar_time DESC LIMIT ?",
        (symbol, n),
    )
    return list(reversed(rows))  # oldest → newest


def _load_sentiment_history(symbol: str, n: int = 10) -> list[float]:
    """Fetch the last n sentiment scores for a symbol."""
    rows = query(
        "SELECT score FROM sentiment_scores "
        "WHERE symbol=? OR symbol='GENERAL' "
        "ORDER BY scored_at DESC LIMIT ?",
        (symbol, n),
    )
    return [r["score"] for r in reversed(rows)]


def handle_stock(topic: str, msg: dict) -> None:
    """
    Process one stock bar message from stock-topic.
    msg keys: symbol, open, high, low, close, volume, pct_change, timestamp
    """
    symbol = msg.get("symbol")
    if not symbol:
        return

    # ── Load history ──────────────────────────────────────────────────────────
    prices     = _load_price_history(symbol, n=35)
    sentiments = _load_sentiment_history(symbol, n=10)

    # ── Feature engineering ───────────────────────────────────────────────────
    features = compute_features(prices, sentiments)
    if features is None:
        logger.debug(f"[{symbol}] insufficient history ({len(prices)} bars) — skipping")
        return

    # ── XGBoost inference ─────────────────────────────────────────────────────
    result = predict(features)
    if result["direction"] == "UNKNOWN":
        logger.debug(f"[{symbol}] model not ready — skipping")
        return

    # ── Build prediction record ───────────────────────────────────────────────
    sentiment_score = features.get("sentiment_avg_3", 0.0)
    close_price     = msg.get("close", 0.0)
    now             = datetime.now(timezone.utc).isoformat()

    prediction = {
        "symbol":          symbol,
        "direction":       result["direction"],
        "confidence":      result["confidence"],
        "sentiment_score": round(sentiment_score, 4),
        "close_price":     close_price,
        "features_json":   json.dumps(features),
        "predicted_at":    now,
    }

    # ── Publish to prediction-topic ───────────────────────────────────────────
    payload = {
        "symbol":          symbol,
        "direction":       result["direction"],
        "confidence":      result["confidence"],
        "prob_up":         result["prob_up"],
        "prob_down":       result["prob_down"],
        "sentiment_score": sentiment_score,
        "close_price":     close_price,
        "predicted_at":    now,
    }
    _get_producer().send(PREDICTION_TOPIC, value=payload, key=symbol)
    _get_producer().flush()

    # ── Persist to SQLite ─────────────────────────────────────────────────────
    insert_prediction(prediction)

    direction_icon = "▲" if result["direction"] == "UP" else "▼"
    logger.info(
        f"[{symbol}] {direction_icon} {result['direction']:<4}  "
        f"conf={result['confidence']:.3f}  "
        f"sentiment={sentiment_score:+.3f}  "
        f"close=${close_price}"
    )


if __name__ == "__main__":
    init_db()
    logger.info("Prediction consumer starting…")
    consumer = BaseConsumer(
        topics=[STOCK_TOPIC],
        group_id="prediction-consumer-group",
    )
    consumer.run(handle_stock)
