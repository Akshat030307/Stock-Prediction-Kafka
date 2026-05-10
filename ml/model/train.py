"""
ml/model/train.py
──────────────────
Train an XGBoost binary classifier on historical daily OHLCV data.

Target: will the next bar's close be HIGHER than the current bar's close?
  1 = UP   (price goes up)
  0 = DOWN (price goes down or flat)

Data source: yfinance — downloads 2 years of daily bars per symbol.
Output:      ml/model/artifacts/xgb_model.pkl

Run:
    python -m ml.model.train
    python -m ml.model.train --symbols AAPL MSFT TSLA --period 3y
"""

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import yfinance as yf
from dotenv import load_dotenv
from loguru import logger
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier

from ml.features.feature_engineering import compute_features, FEATURE_COLUMNS

load_dotenv()

logger.remove()
logger.add(sys.stderr, level="INFO",
           format="<green>{time:HH:mm:ss}</green> | <level>{level:<8}</level> | {message}")

DEFAULT_SYMBOLS = [s.strip() for s in os.getenv("WATCH_SYMBOLS", "AAPL,MSFT,GOOGL,AMZN,TSLA").split(",")]
MODEL_PATH      = Path(os.getenv("MODEL_PATH", "ml/model/artifacts/xgb_model.pkl"))


# ─────────────────────────────────────────────────────────────────────────────
# Data preparation
# ─────────────────────────────────────────────────────────────────────────────

def download_history(symbols: list[str], period: str = "2y") -> pd.DataFrame:
    """Download daily OHLCV for each symbol and combine into one DataFrame."""
    all_dfs = []
    for symbol in symbols:
        logger.info(f"Downloading {symbol} ({period})…")
        try:
            df = yf.Ticker(symbol).history(period=period, interval="1d", auto_adjust=True)
            if df.empty:
                logger.warning(f"No data for {symbol}")
                continue
            df = df.reset_index()
            df.columns = [c.lower() for c in df.columns]
            df["symbol"] = symbol
            all_dfs.append(df)
        except Exception as exc:
            logger.error(f"[{symbol}] download failed: {exc}")
    if not all_dfs:
        raise RuntimeError("No data downloaded — check network and symbols")
    return pd.concat(all_dfs, ignore_index=True)


def build_dataset(df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """
    Build feature matrix X and target vector y from the combined DataFrame.

    For each symbol, slides a 30-bar window over the data,
    computes features for that window, and sets the target as
    1 if close[t+1] > close[t] else 0.
    """
    X_rows, y_rows = [], []
    WINDOW = 30  # minimum bars needed for all features

    for symbol, group in df.groupby("symbol"):
        group = group.sort_values("date").reset_index(drop=True)
        closes  = group["close"].tolist()
        volumes = group["volume"].tolist()

        for i in range(WINDOW, len(group) - 1):
            window_prices = [
                {"close": closes[j], "volume": volumes[j]}
                for j in range(i - WINDOW, i + 1)
            ]
            features = compute_features(window_prices, sentiment_scores=[])
            if features is None:
                continue
            # Target: did price go UP next bar?
            target = 1 if closes[i + 1] > closes[i] else 0
            X_rows.append([features[col] for col in FEATURE_COLUMNS])
            y_rows.append(target)

    if not X_rows:
        raise RuntimeError("Feature matrix is empty — not enough historical data")

    logger.info(f"Dataset: {len(X_rows)} samples | "
                f"UP={sum(y_rows)} ({100*sum(y_rows)/len(y_rows):.1f}%) | "
                f"DOWN={len(y_rows)-sum(y_rows)}")

    return np.array(X_rows, dtype=np.float32), np.array(y_rows, dtype=np.int8)


# ─────────────────────────────────────────────────────────────────────────────
# Training
# ─────────────────────────────────────────────────────────────────────────────

def train(symbols: list[str], period: str = "2y") -> None:
    # 1. Download data
    df = download_history(symbols, period)

    # 2. Build features
    X, y = build_dataset(df)

    # 3. Train / test split (no shuffle — preserves time order)
    split = int(len(X) * 0.8)
    X_train, X_test = X[:split], X[split:]
    y_train, y_test = y[:split], y[split:]
    logger.info(f"Train: {len(X_train)} | Test: {len(X_test)}")

    # 4. Train XGBoost
    model = XGBClassifier(
        n_estimators=300,
        max_depth=4,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        use_label_encoder=False,
        eval_metric="logloss",
        random_state=42,
        n_jobs=-1,
    )
    logger.info("Training XGBoost…")
    model.fit(
        X_train, y_train,
        eval_set=[(X_test, y_test)],
        verbose=50,
    )

    # 5. Evaluate
    y_pred = model.predict(X_test)
    acc    = accuracy_score(y_test, y_pred)
    logger.info(f"Test accuracy: {acc:.4f}")
    print(classification_report(y_test, y_pred, target_names=["DOWN", "UP"]))

    # 6. Save model + metadata
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    artifact = {
        "model":           model,
        "feature_columns": FEATURE_COLUMNS,
        "symbols":         symbols,
        "trained_at":      datetime.utcnow().isoformat(),
        "test_accuracy":   round(acc, 4),
        "n_train":         len(X_train),
        "n_test":          len(X_test),
    }
    joblib.dump(artifact, MODEL_PATH)
    logger.success(f"Model saved to {MODEL_PATH}  (accuracy={acc:.4f})")


# ─────────────────────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train XGBoost stock direction model")
    parser.add_argument("--symbols", nargs="+", default=DEFAULT_SYMBOLS)
    parser.add_argument("--period",  default="2y",
                        help="yfinance period string: 1y, 2y, 5y")
    args = parser.parse_args()

    logger.info(f"Training on symbols={args.symbols} period={args.period}")
    train(symbols=args.symbols, period=args.period)
