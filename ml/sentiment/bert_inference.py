"""
ml/sentiment/bert_inference.py
────────────────────────────────
Lightweight sentiment analysis using DistilBERT fine-tuned on SST-2.

Model: distilbert-base-uncased-finetuned-sst-2-english
Size:  ~260 MB  (downloaded once, cached by HuggingFace)
Speed: ~40 ms/headline on CPU  (adequate for news volume)

Output per headline:
  score  : float  -1.0 (very negative) … +1.0 (very positive)
  label  : str    POSITIVE | NEGATIVE
  confidence: float  0.0 … 1.0  (raw model probability)
"""

from __future__ import annotations

import sys
from functools import lru_cache

from loguru import logger

# Lazily import torch/transformers so the rest of the system starts even if
# they're not installed yet (consumers guard against missing model)
try:
    from transformers import pipeline
    _TRANSFORMERS_AVAILABLE = True
except ImportError:
    _TRANSFORMERS_AVAILABLE = False
    logger.warning("transformers not installed — sentiment will return 0.0. Run: pip install transformers torch")

# Maximum headline length the model processes (tokens); truncate silently
MAX_LENGTH = 128


@lru_cache(maxsize=1)
def _load_pipeline():
    """Load model once; cache in memory for the lifetime of the process."""
    logger.info("Loading DistilBERT sentiment model (first call only)…")
    pipe = pipeline(
        task="sentiment-analysis",
        model="distilbert-base-uncased-finetuned-sst-2-english",
        truncation=True,
        max_length=MAX_LENGTH,
        # device=-1 → CPU; change to device=0 for GPU if available
        device=-1,
    )
    logger.info("DistilBERT loaded ✓")
    return pipe


def analyse(headline: str) -> dict:
    """
    Run sentiment analysis on a single headline.

    Returns:
        {
            "score":      float,   # -1.0 … +1.0
            "label":      str,     # "POSITIVE" | "NEGATIVE"
            "confidence": float,   # 0.0 … 1.0
        }
    """
    if not _TRANSFORMERS_AVAILABLE or not headline.strip():
        return {"score": 0.0, "label": "NEUTRAL", "confidence": 0.0}

    try:
        pipe   = _load_pipeline()
        result = pipe(headline[:512])[0]   # list of 1 result

        label      = result["label"]       # "POSITIVE" or "NEGATIVE"
        confidence = round(result["score"], 4)

        # Map to -1.0 … +1.0 scale
        # POSITIVE confidence 0.9 → score  0.9
        # NEGATIVE confidence 0.9 → score -0.9
        if label == "POSITIVE":
            score = confidence
        else:
            score = -confidence

        return {
            "score":      round(score, 4),
            "label":      label,
            "confidence": confidence,
        }

    except Exception as exc:
        logger.error(f"Sentiment inference error: {exc}")
        return {"score": 0.0, "label": "NEUTRAL", "confidence": 0.0}


def analyse_batch(headlines: list[str]) -> list[dict]:
    """
    Batch inference — more efficient than calling analyse() in a loop
    when processing many headlines at once.
    """
    if not _TRANSFORMERS_AVAILABLE or not headlines:
        return [{"score": 0.0, "label": "NEUTRAL", "confidence": 0.0}] * len(headlines)

    try:
        pipe    = _load_pipeline()
        inputs  = [h[:512] for h in headlines]
        results = pipe(inputs)

        output = []
        for r in results:
            label      = r["label"]
            confidence = round(r["score"], 4)
            score      = confidence if label == "POSITIVE" else -confidence
            output.append({"score": round(score, 4), "label": label, "confidence": confidence})
        return output

    except Exception as exc:
        logger.error(f"Batch sentiment error: {exc}")
        return [{"score": 0.0, "label": "NEUTRAL", "confidence": 0.0}] * len(headlines)
