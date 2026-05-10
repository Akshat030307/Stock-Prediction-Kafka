"""backend/routers/sentiment.py — GET /api/sentiment"""

from fastapi import APIRouter, Query
from backend.schemas import SentimentRecord
from shared.database import query

router = APIRouter()


@router.get("/sentiment", response_model=list[SentimentRecord])
def get_sentiment(
    symbol: str = Query("AAPL", description="Ticker symbol"),
    limit:  int = Query(50,     description="Number of recent sentiment scores"),
):
    rows = query(
        "SELECT id, symbol, headline, score, label, confidence, scored_at "
        "FROM sentiment_scores WHERE symbol=? OR symbol='GENERAL' "
        "ORDER BY scored_at DESC LIMIT ?",
        (symbol.upper(), limit),
    )
    return list(reversed(rows))
