# 📈 Real-Time Stock Price Prediction using News Sentiment Analysis

A production-style end-to-end ML system that ingests live stock and news data, analyses sentiment with DistilBERT, predicts price direction with XGBoost, streams everything through Apache Kafka, and displays it all in a real-time React dashboard.

![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![Kafka](https://img.shields.io/badge/Apache_Kafka-7.6-231F20?logo=apachekafka&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?logo=fastapi&logoColor=white)
![XGBoost](https://img.shields.io/badge/XGBoost-2.0-orange)
![License](https://img.shields.io/badge/License-MIT-green)

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      DATA INGESTION                         │
│   yfinance (free)            NewsAPI (free, 100 req/day)    │
│       │                              │                      │
│  Stock Producer                 News Producer               │
└───────┼──────────────────────────────┼─────────────────────┘
        │                              │
        ▼                              ▼
┌─────────────────────────────────────────────────────────────┐
│                     APACHE KAFKA                            │
│  ┌─────────────┐  ┌─────────────┐  ┌───────────────────┐   │
│  │ stock-topic │  │ news-topic  │  │ prediction-topic  │   │
│  └──────┬──────┘  └──────┬──────┘  └─────────┬─────────┘   │
└─────────┼────────────────┼─────────────────── ┼ ───────────┘
          │                │                    │
          ▼                ▼                    ▼
┌─────────────────────────────────────────────────────────────┐
│                     ML PIPELINE                             │
│  Prediction Consumer  Sentiment Consumer  Monitor Consumer  │
│  (XGBoost inference)  (DistilBERT NLP)   (Drift detection) │
└─────────────────────────────────────────────────────────────┘
                          │
                    ┌─────▼──────┐
                    │  SQLite DB │
                    └─────┬──────┘
                          │
                  ┌───────▼────────┐
                  │ FastAPI  :8000 │
                  └───────┬────────┘
                          │
                  ┌───────▼────────┐
                  │ React    :5173 │
                  └────────────────┘
```

---

## Features

- **Live stock data** via yfinance — no API key needed
- **News sentiment** via NewsAPI free tier — DistilBERT scores every headline
- **Real-time Kafka streaming** — three topics, three consumer groups
- **XGBoost classifier** — predicts UP / DOWN with confidence score
- **Model monitoring** — drift detection, confidence collapse, sentiment spike alerts
- **FastAPI backend** — 8 REST endpoints, auto-generated Swagger docs
- **React dashboard** — dark theme, Recharts, auto-refreshes every 5 seconds
- **100% free APIs** — runs entirely locally, no cloud account needed

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Data ingestion | yfinance, NewsAPI, requests |
| Message streaming | Apache Kafka 7.6, kafka-python |
| NLP | HuggingFace Transformers, DistilBERT |
| ML model | XGBoost, scikit-learn, pandas |
| Feature engineering | RSI, MACD, Bollinger Bands, sentiment trends |
| Persistence | SQLite (WAL mode) |
| Backend API | FastAPI, Pydantic v2, uvicorn |
| Frontend | React 18, Tailwind CSS, Recharts, Vite |
| Infrastructure | Docker, docker-compose |

---

## Prerequisites

| Tool | Version |
|------|---------|
| Python | >= 3.11 |
| Node.js | >= 18 |
| Docker Desktop | any |

---

## Quick Start

### 1. Clone and configure

```bash
git clone https://github.com/your-username/stock-prediction-system.git
cd stock-prediction-system
cp .env.example .env
# Edit .env — set NEWS_API_KEY (free at newsapi.org/register)
```

### 2. Python environment

```bash
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Start Kafka

```bash
docker compose up -d
docker compose ps             # wait until all show "healthy"
```

### 4. Train the model

```bash
python -m ml.model.train
# Downloads 2 years of OHLCV history, trains XGBoost
# Output: ml/model/artifacts/xgb_model.pkl
```

### 5. Start all services (4 terminals)

```bash
# Terminal 1
bash scripts/start_producers.sh

# Terminal 2
bash scripts/start_consumers.sh

# Terminal 3
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000

# Terminal 4
cd frontend && npm install && npm run dev
```

### 6. Open

| Service | URL |
|---------|-----|
| Dashboard | http://localhost:5173 |
| API docs | http://localhost:8000/docs |
| Kafka UI | http://localhost:8080 |

> Predictions appear after ~30 bars per symbol accumulate (~30 minutes at default poll rate).

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/stocks?symbol=AAPL&limit=100` | Recent OHLCV bars |
| GET | `/api/news?symbol=AAPL&limit=20` | Latest news articles |
| GET | `/api/sentiment?symbol=AAPL&limit=50` | Sentiment scores |
| GET | `/api/predict?symbol=AAPL&limit=50` | Historical predictions |
| GET | `/api/predict/latest?symbol=AAPL` | Most recent prediction |
| GET | `/api/metrics` | System-wide statistics |
| GET | `/api/alerts?limit=20` | Monitoring alerts |
| GET | `/health` | Health check |

---

## ML Model

### Features (16 total)

| Category | Features |
|----------|---------|
| Returns | `returns_1`, `returns_5`, `returns_10` |
| Moving averages | `sma_5`, `sma_10`, `sma_20`, `ema_12`, `ema_26` |
| Trend | `macd`, `price_above_sma20` |
| Momentum | `rsi_14` |
| Volatility | `bb_width` |
| Volume | `volume_ratio` |
| Sentiment | `sentiment_avg_3`, `sentiment_avg_10`, `sentiment_trend` |

### Swapping the model

The application is fully decoupled from model internals via `ml/model/predict.py`.
To swap in LightGBM, CatBoost, a neural net, or retune hyperparameters:
1. Edit `ml/model/train.py`
2. Retrain: `python -m ml.model.train`
3. Restart consumers — no other changes needed

---

## Configuration

```bash
NEWS_API_KEY=your_key           # newsapi.org/register (free)
WATCH_SYMBOLS=AAPL,MSFT,GOOGL   # comma-separated tickers
STOCK_POLL_INTERVAL=60          # seconds between stock fetches
NEWS_POLL_INTERVAL=900          # keep >= 864 to stay under free quota
DRIFT_WINDOW=50                 # rolling window for drift checks
DRIFT_THRESHOLD=0.75            # alert if UP% exceeds this
```

---

## Troubleshooting

**Kafka connection refused**
```bash
docker compose up -d && docker compose ps
```

**yfinance returns empty data**
```bash
pip install --upgrade yfinance
rm -rf ~/.cache/py-yfinance
```

**Model not found**
```bash
python -m ml.model.train
```

**No predictions appearing**
The prediction consumer needs >= 30 stored bars per symbol before features can be computed. Wait ~30 minutes after starting producers.

**NewsAPI 429**
Set `NEWS_POLL_INTERVAL=1800` in `.env` (30 req/day).

---


