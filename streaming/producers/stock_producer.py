"""
streaming/producers/stock_producer.py
───────────────────────────────────────
Fetches OHLCV data from yfinance → publishes to stock-topic.
Also writes every bar to SQLite for the ML pipeline to consume.

Run: python -m streaming.producers.stock_producer
"""

import os
import signal
import sys
import time
from datetime import datetime, timezone

import yfinance as yf
from dotenv import load_dotenv
from loguru import logger

from streaming.producers.base_producer import BaseProducer
from shared.database import init_db, insert_stock_price

load_dotenv()

KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
STOCK_TOPIC     = os.getenv("KAFKA_STOCK_TOPIC",        "stock-topic")
WATCH_SYMBOLS   = [s.strip() for s in os.getenv("WATCH_SYMBOLS", "AAPL,MSFT,GOOGL,AMZN,TSLA").split(",")]
POLL_INTERVAL   = int(os.getenv("STOCK_POLL_INTERVAL",  "60"))

logger.remove()
logger.add(sys.stderr, level=os.getenv("LOG_LEVEL", "INFO"),
           format="<green>{time:HH:mm:ss}</green> | <level>{level:<8}</level> | {message}")


def fetch_stock(symbol: str) -> dict | None:
    try:
        df = yf.Ticker(symbol).history(period="1d", interval="1m", auto_adjust=True)
        if df.empty:
            logger.warning(f"[{symbol}] empty — market may be closed")
            return None
        latest    = df.iloc[-1]
        prev_close = df.iloc[-2]["Close"] if len(df) > 1 else latest["Close"]
        pct_change = round(((latest["Close"] - prev_close) / prev_close) * 100, 4)
        return {
            "symbol":     symbol,
            "open":       round(float(latest["Open"]),  4),
            "high":       round(float(latest["High"]),  4),
            "low":        round(float(latest["Low"]),   4),
            "close":      round(float(latest["Close"]), 4),
            "volume":     int(latest["Volume"]),
            "pct_change": pct_change,
            "timestamp":  df.index[-1].isoformat(),
            "fetched_at": datetime.now(timezone.utc).isoformat(),
        }
    except Exception as exc:
        logger.error(f"[{symbol}] fetch error: {exc}")
        return None


class StockProducer:
    def __init__(self):
        init_db()
        self.producer = BaseProducer(KAFKA_BOOTSTRAP)
        self._running = False

    def run_once(self) -> None:
        pushed = 0
        for symbol in WATCH_SYMBOLS:
            record = fetch_stock(symbol)
            if record:
                self.producer.send(STOCK_TOPIC, value=record, key=symbol)
                insert_stock_price(record)   # also persist to SQLite
                pushed += 1
                logger.info(f"[{symbol}] close={record['close']} Δ{record['pct_change']:+.2f}%")
            time.sleep(0.3)
        self.producer.flush()
        logger.info(f"Pushed {pushed}/{len(WATCH_SYMBOLS)} → {STOCK_TOPIC}")

    def run(self) -> None:
        self._running = True
        signal.signal(signal.SIGINT,  self._stop)
        signal.signal(signal.SIGTERM, self._stop)
        logger.info(f"Stock producer started | symbols={WATCH_SYMBOLS} | interval={POLL_INTERVAL}s")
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
    StockProducer().run()
