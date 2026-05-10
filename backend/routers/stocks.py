"""backend/routers/stocks.py — GET /api/stocks"""

from fastapi import APIRouter, Query
from backend.schemas import StockBar
from shared.database import query

router = APIRouter()


@router.get("/stocks", response_model=list[StockBar])
def get_stocks(
    symbol: str = Query("AAPL", description="Ticker symbol"),
    limit:  int = Query(100,    description="Number of recent bars to return"),
):
    rows = query(
        "SELECT symbol, open, high, low, close, volume, pct_change, bar_time, fetched_at "
        "FROM stock_prices WHERE symbol=? ORDER BY bar_time DESC LIMIT ?",
        (symbol.upper(), limit),
    )
    # Return in chronological order for charting
    return list(reversed(rows))
