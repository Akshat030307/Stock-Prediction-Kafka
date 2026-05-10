"""
ml/features/feature_engineering.py
─────────────────────────────────────
Converts raw OHLCV rows + sentiment scores into an XGBoost feature vector.

Features produced (all normalised / stationary):
  Price-based  : returns_1, returns_5, returns_10
  Moving avgs  : sma_5, sma_10, sma_20, ema_12, ema_26
  Trend        : macd (ema_12 - ema_26), price_above_sma20
  Momentum     : rsi_14
  Volatility   : bb_width (Bollinger Band width / close)
  Volume       : volume_ratio (current vol / 5-bar avg vol)
  Sentiment    : sentiment_avg_3 (latest 3 scores avg)
                 sentiment_avg_10
                 sentiment_trend (avg_3 - avg_10)

FEATURE_COLUMNS is the canonical ordered list used in both train and inference.
Never reorder it — XGBoost models are feature-position sensitive.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

# ── Canonical feature list ────────────────────────────────────────────────────
FEATURE_COLUMNS = [
    "returns_1",
    "returns_5",
    "returns_10",
    "sma_5",
    "sma_10",
    "sma_20",
    "ema_12",
    "ema_26",
    "macd",
    "price_above_sma20",
    "rsi_14",
    "bb_width",
    "volume_ratio",
    "sentiment_avg_3",
    "sentiment_avg_10",
    "sentiment_trend",
]


# ─────────────────────────────────────────────────────────────────────────────
# Core calculations
# ─────────────────────────────────────────────────────────────────────────────

def _rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    gain  = delta.clip(lower=0).rolling(period).mean()
    loss  = (-delta.clip(upper=0)).rolling(period).mean()
    rs    = gain / loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


def compute_features(
    prices: list[dict],
    sentiment_scores: list[float],
) -> dict[str, float] | None:
    """
    Build one feature vector from a price history + sentiment history.

    Args:
        prices          : list of dicts with at least {"close", "volume"} keys,
                          ordered oldest → newest. Need ≥ 30 bars for all features.
        sentiment_scores: list of floats (-1..1) ordered oldest → newest.
                          May be empty — sentiment features default to 0.

    Returns:
        dict mapping each FEATURE_COLUMNS name to a float,
        or None if there are too few bars to compute reliable features.
    """
    if len(prices) < 20:
        return None  # not enough data yet

    df = pd.DataFrame(prices)
    closes  = df["close"].astype(float)
    volumes = df["volume"].astype(float)

    # ── Returns ───────────────────────────────────────────────────────────────
    returns_1  = closes.pct_change(1).iloc[-1]
    returns_5  = closes.pct_change(5).iloc[-1]  if len(closes) > 5  else 0.0
    returns_10 = closes.pct_change(10).iloc[-1] if len(closes) > 10 else 0.0

    # ── Moving averages ───────────────────────────────────────────────────────
    c = closes.iloc[-1]
    sma_5  = closes.rolling(5).mean().iloc[-1]
    sma_10 = closes.rolling(10).mean().iloc[-1]
    sma_20 = closes.rolling(20).mean().iloc[-1]
    ema_12 = closes.ewm(span=12, adjust=False).mean().iloc[-1]
    ema_26 = closes.ewm(span=26, adjust=False).mean().iloc[-1]
    macd   = ema_12 - ema_26
    price_above_sma20 = 1.0 if c > sma_20 else 0.0

    # ── RSI ───────────────────────────────────────────────────────────────────
    rsi_val = _rsi(closes, 14).iloc[-1]
    rsi_14  = rsi_val if not np.isnan(rsi_val) else 50.0

    # ── Bollinger Band width ──────────────────────────────────────────────────
    roll20_std  = closes.rolling(20).std().iloc[-1]
    bb_upper    = sma_20 + 2 * roll20_std
    bb_lower    = sma_20 - 2 * roll20_std
    bb_width    = (bb_upper - bb_lower) / c if c != 0 else 0.0

    # ── Volume ratio ─────────────────────────────────────────────────────────
    vol_sma5   = volumes.rolling(5).mean().iloc[-1]
    volume_ratio = (volumes.iloc[-1] / vol_sma5) if vol_sma5 != 0 else 1.0

    # ── Sentiment ─────────────────────────────────────────────────────────────
    if sentiment_scores:
        s = list(sentiment_scores)
        sentiment_avg_3  = float(np.mean(s[-3:]))
        sentiment_avg_10 = float(np.mean(s[-10:]))
        sentiment_trend  = sentiment_avg_3 - sentiment_avg_10
    else:
        sentiment_avg_3  = 0.0
        sentiment_avg_10 = 0.0
        sentiment_trend  = 0.0

    # ── Assemble and sanitise ─────────────────────────────────────────────────
    raw = {
        "returns_1":          returns_1,
        "returns_5":          returns_5,
        "returns_10":         returns_10,
        "sma_5":              sma_5,
        "sma_10":             sma_10,
        "sma_20":             sma_20,
        "ema_12":             ema_12,
        "ema_26":             ema_26,
        "macd":               macd,
        "price_above_sma20":  price_above_sma20,
        "rsi_14":             rsi_14,
        "bb_width":           bb_width,
        "volume_ratio":       volume_ratio,
        "sentiment_avg_3":    sentiment_avg_3,
        "sentiment_avg_10":   sentiment_avg_10,
        "sentiment_trend":    sentiment_trend,
    }

    # Replace NaN / inf with 0 (safe fallback for baseline)
    features = {
        k: 0.0 if (np.isnan(v) or np.isinf(v)) else round(float(v), 6)
        for k, v in raw.items()
    }

    return features


def features_to_array(features: dict[str, float]) -> np.ndarray:
    """Convert feature dict to a 1×N numpy array in canonical column order."""
    row = [features.get(col, 0.0) for col in FEATURE_COLUMNS]
    return np.array(row, dtype=np.float32).reshape(1, -1)
