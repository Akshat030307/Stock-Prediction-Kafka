"""
backend/schemas.py
────────────────────
Pydantic v2 response models for all FastAPI endpoints.
"""

from typing import Optional
from pydantic import BaseModel


class StockBar(BaseModel):
    symbol:     str
    open:       float
    high:       float
    low:        float
    close:      float
    volume:     int
    pct_change: float
    bar_time:   str
    fetched_at: Optional[str] = None


class NewsArticle(BaseModel):
    id:           int
    symbol:       str
    headline:     str
    description:  Optional[str] = None
    url:          Optional[str] = None
    source:       Optional[str] = None
    published_at: Optional[str] = None
    fetched_at:   Optional[str] = None


class SentimentRecord(BaseModel):
    id:         int
    symbol:     str
    headline:   Optional[str] = None
    score:      float
    label:      str
    confidence: float
    scored_at:  str


class PredictionRecord(BaseModel):
    id:              int
    symbol:          str
    direction:       str
    confidence:      float
    sentiment_score: float
    close_price:     Optional[float] = None
    predicted_at:    str


class MonitoringAlert(BaseModel):
    id:         int
    alert_type: str
    symbol:     Optional[str] = None
    message:    str
    severity:   str
    created_at: str


class MetricsSummary(BaseModel):
    total_predictions:  int
    up_count:           int
    down_count:         int
    up_pct:             float
    avg_confidence:     float
    total_alerts:       int
    high_alerts:        int
    symbols_tracked:    list[str]
    last_updated:       Optional[str] = None


class SymbolList(BaseModel):
    symbols: list[str]
