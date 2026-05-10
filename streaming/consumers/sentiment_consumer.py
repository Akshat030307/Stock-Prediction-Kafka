"""
streaming/consumers/sentiment_consumer.py
───────────────────────────────────────────
Subscribes to news-topic.
For each article: runs DistilBERT sentiment inference.
Writes result to SQLite sentiment_scores table.

Run: python -m streaming.consumers.sentiment_consumer
"""

import os
import sys
from datetime import datetime, timezone

from dotenv import load_dotenv
from loguru import logger

from streaming.consumers.base_consumer import BaseConsumer
from ml.sentiment.bert_inference import analyse
from shared.database import init_db, insert_sentiment

load_dotenv()

logger.remove()
logger.add(sys.stderr, level=os.getenv("LOG_LEVEL", "INFO"),
           format="<green>{time:HH:mm:ss}</green> | <level>{level:<8}</level> | {message}")

NEWS_TOPIC = os.getenv("KAFKA_NEWS_TOPIC", "news-topic")


def handle_news(topic: str, msg: dict) -> None:
    """
    Process one news message.
    msg keys: symbol, headline, description, url, source, published_at, fetched_at
    """
    headline = msg.get("headline", "")
    symbol   = msg.get("symbol",   "GENERAL")
    url      = msg.get("url",      "")

    if not headline:
        return

    # Run DistilBERT sentiment
    result = analyse(headline)

    record = {
        "symbol":     symbol,
        "headline":   headline,
        "url":        url,
        "score":      result["score"],
        "label":      result["label"],
        "confidence": result["confidence"],
        "scored_at":  datetime.now(timezone.utc).isoformat(),
    }

    insert_sentiment(record)
    logger.info(
        f"[{symbol}] {result['label']:<8} score={result['score']:+.3f}  "
        f"conf={result['confidence']:.3f}  |  {headline[:60]}"
    )


if __name__ == "__main__":
    init_db()
    logger.info("Sentiment consumer starting — loading DistilBERT…")
    consumer = BaseConsumer(
        topics=[NEWS_TOPIC],
        group_id="sentiment-consumer-group",
    )
    consumer.run(handle_news)
