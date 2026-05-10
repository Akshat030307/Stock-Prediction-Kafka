"""backend/routers/news.py — GET /api/news"""

from fastapi import APIRouter, Query
from backend.schemas import NewsArticle
from shared.database import query

router = APIRouter()


@router.get("/news", response_model=list[NewsArticle])
def get_news(
    symbol: str = Query("AAPL", description="Ticker symbol or GENERAL"),
    limit:  int = Query(20,     description="Number of recent articles"),
):
    rows = query(
        "SELECT id, symbol, headline, description, url, source, published_at, fetched_at "
        "FROM news_articles WHERE symbol=? OR symbol='GENERAL' "
        "ORDER BY published_at DESC LIMIT ?",
        (symbol.upper(), limit),
    )
    return rows
