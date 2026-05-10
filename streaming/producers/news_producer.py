"""
streaming/producers/news_producer.py
──────────────────────────────────────
Fetches financial headlines from NewsAPI → publishes to news-topic.
Also persists articles to SQLite.

Free-tier quota: 100 req/day. Default interval 900 s = ~96 req/day.

Run: python -m streaming.producers.news_producer
"""

import os
import signal
import sys
import time
from datetime import datetime, timezone

import requests
from dotenv import load_dotenv
from loguru import logger

from streaming.producers.base_producer import BaseProducer
from shared.database import init_db, insert_news_article

load_dotenv()

KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
NEWS_TOPIC      = os.getenv("KAFKA_NEWS_TOPIC", "news-topic")
NEWS_API_KEY    = os.getenv("NEWS_API_KEY", "")
WATCH_SYMBOLS   = [s.strip() for s in os.getenv("WATCH_SYMBOLS", "AAPL,MSFT,GOOGL,AMZN,TSLA").split(",")]
POLL_INTERVAL   = int(os.getenv("NEWS_POLL_INTERVAL", "900"))

SYMBOL_TO_COMPANY = {
    "AAPL": "Apple", "MSFT": "Microsoft", "GOOGL": "Google",
    "AMZN": "Amazon", "TSLA": "Tesla", "META": "Meta",
    "NVDA": "NVIDIA", "NFLX": "Netflix",
}

logger.remove()
logger.add(sys.stderr, level=os.getenv("LOG_LEVEL", "INFO"),
           format="<green>{time:HH:mm:ss}</green> | <level>{level:<8}</level> | {message}")


def infer_symbol(headline: str, description: str) -> str:
    text = f"{headline} {description}".upper()
    for sym in WATCH_SYMBOLS:
        if f" {sym} " in text or f"${sym}" in text:
            return sym
    text_lower = f"{headline} {description}".lower()
    for sym, company in SYMBOL_TO_COMPANY.items():
        if sym in WATCH_SYMBOLS and company.lower() in text_lower:
            return sym
    return "GENERAL"


def build_query() -> str:
    terms = []
    for sym in WATCH_SYMBOLS:
        terms.append(sym)
        if sym in SYMBOL_TO_COMPANY:
            terms.append(SYMBOL_TO_COMPANY[sym])
    return " OR ".join(terms)


def fetch_news() -> list[dict]:
    if not NEWS_API_KEY:
        logger.error("NEWS_API_KEY not set — get free key at https://newsapi.org/register")
        return []
    try:
        resp = requests.get(
            "https://newsapi.org/v2/everything",
            params={"q": build_query(), "language": "en",
                    "sortBy": "publishedAt", "pageSize": 20, "apiKey": NEWS_API_KEY},
            timeout=10,
        )
        if resp.status_code == 429:
            logger.warning("NewsAPI rate limit hit — skipping cycle")
            return []
        if resp.status_code == 401:
            logger.error("NewsAPI 401 — invalid API key")
            return []
        resp.raise_for_status()
        data = resp.json()
        if data.get("status") != "ok":
            logger.error(f"NewsAPI error: {data.get('message')}")
            return []
        now = datetime.now(timezone.utc).isoformat()
        results = []
        for a in data.get("articles", []):
            headline = (a.get("title") or "").strip()
            if not headline or headline == "[Removed]":
                continue
            desc = (a.get("description") or "")
            results.append({
                "symbol":       infer_symbol(headline, desc),
                "headline":     headline[:512],
                "description":  desc[:1024],
                "url":          a.get("url", ""),
                "source":       a.get("source", {}).get("name", "unknown"),
                "published_at": a.get("publishedAt", now),
                "fetched_at":   now,
            })
        logger.info(f"Fetched {len(results)} articles")
        return results
    except requests.exceptions.Timeout:
        logger.warning("NewsAPI timeout — skipping cycle")
        return []
    except Exception as exc:
        logger.error(f"NewsAPI fetch error: {exc}")
        return []


class NewsProducer:
    def __init__(self):
        init_db()
        self.producer  = BaseProducer(KAFKA_BOOTSTRAP)
        self._seen     = set()
        self._running  = False

    def run_once(self) -> None:
        articles  = fetch_news()
        new_count = 0
        for article in articles:
            if article["url"] in self._seen:
                continue
            self._seen.add(article["url"])
            self.producer.send(NEWS_TOPIC, value=article, key=article["symbol"])
            insert_news_article(article)
            new_count += 1
        self.producer.flush()
        logger.info(f"Published {new_count} new articles → {NEWS_TOPIC}")
        if len(self._seen) > 10_000:
            self._seen.clear()

    def run(self) -> None:
        self._running = True
        signal.signal(signal.SIGINT,  self._stop)
        signal.signal(signal.SIGTERM, self._stop)
        logger.info(f"News producer started | interval={POLL_INTERVAL}s (~{86400//POLL_INTERVAL} req/day)")
        while self._running:
            t0 = time.monotonic()
            try:
                self.run_once()
            except Exception as exc:
                logger.error(f"Cycle error: {exc}")
            time.sleep(max(0, POLL_INTERVAL - (time.monotonic() - t0)))
        self.producer.close()

    def _stop(self, *_) -> None:
        self._running = False


if __name__ == "__main__":
    NewsProducer().run()
