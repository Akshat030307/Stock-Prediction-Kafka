"""backend/routers/predict.py — GET /api/predict"""

from fastapi import APIRouter, Query
from backend.schemas import PredictionRecord
from shared.database import query

router = APIRouter()


@router.get("/predict", response_model=list[PredictionRecord])
def get_predictions(
    symbol: str = Query("AAPL", description="Ticker symbol"),
    limit:  int = Query(50,     description="Number of recent predictions"),
):
    rows = query(
        "SELECT id, symbol, direction, confidence, sentiment_score, close_price, predicted_at "
        "FROM predictions WHERE symbol=? ORDER BY predicted_at DESC LIMIT ?",
        (symbol.upper(), limit),
    )
    return list(reversed(rows))


@router.get("/predict/latest")
def get_latest_prediction(
    symbol: str = Query("AAPL", description="Ticker symbol"),
):
    """Return the single most recent prediction for a symbol."""
    rows = query(
        "SELECT id, symbol, direction, confidence, sentiment_score, close_price, predicted_at "
        "FROM predictions WHERE symbol=? ORDER BY predicted_at DESC LIMIT 1",
        (symbol.upper(),),
    )
    if not rows:
        return {"symbol": symbol, "direction": "UNKNOWN",
                "confidence": 0.0, "message": "No predictions yet — is the ML pipeline running?"}
    return rows[0]
