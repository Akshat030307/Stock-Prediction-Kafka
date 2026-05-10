"""
ml/model/predict.py
─────────────────────
Loads the trained XGBoost artifact and runs inference.

Returns:
    {
        "direction":  "UP" | "DOWN",
        "confidence": float (0.0 – 1.0),
        "prob_up":    float,
        "prob_down":  float,
    }
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
from dotenv import load_dotenv
from loguru import logger

from ml.features.feature_engineering import FEATURE_COLUMNS, features_to_array

load_dotenv()
MODEL_PATH = Path(os.getenv("MODEL_PATH", "ml/model/artifacts/xgb_model.pkl"))


@lru_cache(maxsize=1)
def _load_model():
    """Load the XGBoost artifact once and cache it."""
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Model not found at {MODEL_PATH}. "
            "Run first:  python -m ml.model.train"
        )
    artifact = joblib.load(MODEL_PATH)
    logger.info(
        f"XGBoost model loaded | "
        f"trained_at={artifact.get('trained_at','?')} | "
        f"accuracy={artifact.get('test_accuracy','?')}"
    )
    return artifact


def predict(features: dict[str, float]) -> dict:
    """
    Run a single prediction.

    Args:
        features: dict produced by compute_features()

    Returns:
        dict with direction, confidence, prob_up, prob_down
    """
    try:
        artifact = _load_model()
        model    = artifact["model"]

        X = features_to_array(features)                      # shape (1, N)
        proba    = model.predict_proba(X)[0]                 # [prob_down, prob_up]
        prob_down, prob_up = float(proba[0]), float(proba[1])

        direction  = "UP" if prob_up > prob_down else "DOWN"
        confidence = max(prob_up, prob_down)

        return {
            "direction":  direction,
            "confidence": round(confidence, 4),
            "prob_up":    round(prob_up,    4),
            "prob_down":  round(prob_down,  4),
        }

    except FileNotFoundError as exc:
        logger.warning(str(exc))
        return {"direction": "UNKNOWN", "confidence": 0.0, "prob_up": 0.5, "prob_down": 0.5}
    except Exception as exc:
        logger.error(f"Prediction error: {exc}")
        return {"direction": "UNKNOWN", "confidence": 0.0, "prob_up": 0.5, "prob_down": 0.5}
