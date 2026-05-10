"""
shared/database.py
───────────────────
Single SQLite database shared by all services (consumers + backend API).

Why SQLite?
  No extra infrastructure. Consumers write; FastAPI reads.
  For production, swap the `get_conn()` call for a PostgreSQL pool.

Tables:
  stock_prices      — OHLCV bars from the stock producer
  news_articles     — raw headlines from the news producer
  sentiment_scores  — BERT output per headline
  predictions       — XGBoost inference results
  monitoring_alerts — drift / anomaly alerts from the monitor consumer
"""

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# Resolve DB path relative to project root (one level up from shared/)
_PROJECT_ROOT = Path(__file__).parent.parent
DB_PATH = os.getenv("DB_PATH", str(_PROJECT_ROOT / "data" / "stock_prediction.db"))


# ─────────────────────────────────────────────────────────────────────────────
# Connection factory
# ─────────────────────────────────────────────────────────────────────────────

@contextmanager
def get_conn():
    """Yield a SQLite connection, commit on success, rollback on error."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False, timeout=10)
    conn.row_factory = sqlite3.Row          # rows behave like dicts
    conn.execute("PRAGMA journal_mode=WAL") # allow concurrent reads + writes
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ─────────────────────────────────────────────────────────────────────────────
# Schema initialisation
# ─────────────────────────────────────────────────────────────────────────────

DDL = """
CREATE TABLE IF NOT EXISTS stock_prices (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol      TEXT    NOT NULL,
    open        REAL,
    high        REAL,
    low         REAL,
    close       REAL,
    volume      INTEGER,
    pct_change  REAL,
    bar_time    TEXT,
    fetched_at  TEXT
);
CREATE INDEX IF NOT EXISTS ix_stock_symbol_time ON stock_prices(symbol, bar_time DESC);

CREATE TABLE IF NOT EXISTS news_articles (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol       TEXT NOT NULL,
    headline     TEXT,
    description  TEXT,
    url          TEXT UNIQUE,
    source       TEXT,
    published_at TEXT,
    fetched_at   TEXT
);
CREATE INDEX IF NOT EXISTS ix_news_symbol ON news_articles(symbol, published_at DESC);

CREATE TABLE IF NOT EXISTS sentiment_scores (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol      TEXT NOT NULL,
    headline    TEXT,
    url         TEXT,
    score       REAL,   -- normalised: -1.0 (very negative) … +1.0 (very positive)
    label       TEXT,   -- POSITIVE | NEGATIVE | NEUTRAL
    confidence  REAL,   -- raw model probability
    scored_at   TEXT
);
CREATE INDEX IF NOT EXISTS ix_sentiment_symbol ON sentiment_scores(symbol, scored_at DESC);

CREATE TABLE IF NOT EXISTS predictions (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol          TEXT NOT NULL,
    direction       TEXT,   -- UP | DOWN
    confidence      REAL,   -- 0–1
    sentiment_score REAL,   -- latest avg sentiment used
    close_price     REAL,
    features_json   TEXT,   -- serialised feature dict for debugging
    predicted_at    TEXT
);
CREATE INDEX IF NOT EXISTS ix_pred_symbol ON predictions(symbol, predicted_at DESC);

CREATE TABLE IF NOT EXISTS monitoring_alerts (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    alert_type  TEXT,   -- DRIFT | ANOMALY | INFO
    symbol      TEXT,
    message     TEXT,
    severity    TEXT,   -- LOW | MEDIUM | HIGH
    created_at  TEXT
);
CREATE INDEX IF NOT EXISTS ix_alert_time ON monitoring_alerts(created_at DESC);
"""


def init_db() -> None:
    """Create all tables if they don't exist. Safe to call multiple times."""
    # Ensure data/ directory exists
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)

    with get_conn() as conn:
        conn.executescript(DDL)


# ─────────────────────────────────────────────────────────────────────────────
# Write helpers (used by consumers)
# ─────────────────────────────────────────────────────────────────────────────

def insert_stock_price(record: dict) -> None:
    sql = """
    INSERT INTO stock_prices (symbol, open, high, low, close, volume, pct_change, bar_time, fetched_at)
    VALUES (:symbol, :open, :high, :low, :close, :volume, :pct_change, :timestamp, :fetched_at)
    """
    with get_conn() as conn:
        conn.execute(sql, record)


def insert_news_article(record: dict) -> None:
    sql = """
    INSERT OR IGNORE INTO news_articles (symbol, headline, description, url, source, published_at, fetched_at)
    VALUES (:symbol, :headline, :description, :url, :source, :published_at, :fetched_at)
    """
    with get_conn() as conn:
        conn.execute(sql, record)


def insert_sentiment(record: dict) -> None:
    sql = """
    INSERT INTO sentiment_scores (symbol, headline, url, score, label, confidence, scored_at)
    VALUES (:symbol, :headline, :url, :score, :label, :confidence, :scored_at)
    """
    with get_conn() as conn:
        conn.execute(sql, record)


def insert_prediction(record: dict) -> None:
    sql = """
    INSERT INTO predictions (symbol, direction, confidence, sentiment_score, close_price, features_json, predicted_at)
    VALUES (:symbol, :direction, :confidence, :sentiment_score, :close_price, :features_json, :predicted_at)
    """
    with get_conn() as conn:
        conn.execute(sql, record)


def insert_alert(record: dict) -> None:
    sql = """
    INSERT INTO monitoring_alerts (alert_type, symbol, message, severity, created_at)
    VALUES (:alert_type, :symbol, :message, :severity, :created_at)
    """
    with get_conn() as conn:
        conn.execute(sql, record)


# ─────────────────────────────────────────────────────────────────────────────
# Read helpers (used by FastAPI)
# ─────────────────────────────────────────────────────────────────────────────

def query(sql: str, params: tuple = ()) -> list[dict]:
    """Run a SELECT and return list of dicts."""
    with get_conn() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]
