"""
backend/main.py
────────────────
FastAPI application entry point.

Endpoints:
  GET /api/stocks?symbol=AAPL&limit=100
  GET /api/news?symbol=AAPL&limit=20
  GET /api/sentiment?symbol=AAPL&limit=50
  GET /api/predict?symbol=AAPL&limit=50
  GET /api/predict/latest?symbol=AAPL
  GET /api/metrics
  GET /api/alerts?limit=20
  GET /health

Run:
  uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
"""

import os

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from shared.database import init_db
from backend.routers import stocks, news, sentiment, predict, metrics

load_dotenv()

app = FastAPI(
    title="Stock Prediction API",
    description="Real-time stock price prediction using news sentiment analysis",
    version="1.0.0",
)

# ── CORS — allow the React frontend (localhost:5173) ─────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Register routers under /api prefix ───────────────────────────────────────
for router in [stocks.router, news.router, sentiment.router,
               predict.router, metrics.router]:
    app.include_router(router, prefix="/api")


# ── Lifecycle ─────────────────────────────────────────────────────────────────
@app.on_event("startup")
def startup():
    init_db()


# ── Health check ──────────────────────────────────────────────────────────────
@app.get("/health")
def health():
    return {"status": "ok", "service": "stock-prediction-api"}


# ── Dev entry point ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host=os.getenv("BACKEND_HOST", "0.0.0.0"),
        port=int(os.getenv("BACKEND_PORT", "8000")),
        reload=True,
    )
