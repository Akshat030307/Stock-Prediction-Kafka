import axios from "axios";

// In development: Vite proxies /api → localhost:8000
// In production:  set VITE_API_BASE in .env
const BASE = import.meta.env.VITE_API_BASE || "";

const api = axios.create({ baseURL: BASE, timeout: 8000 });

export const fetchStocks     = (symbol, limit = 100) =>
  api.get("/api/stocks",    { params: { symbol, limit } }).then(r => r.data);

export const fetchNews       = (symbol, limit = 20) =>
  api.get("/api/news",      { params: { symbol, limit } }).then(r => r.data);

export const fetchSentiment  = (symbol, limit = 50) =>
  api.get("/api/sentiment", { params: { symbol, limit } }).then(r => r.data);

export const fetchPredictions = (symbol, limit = 50) =>
  api.get("/api/predict",   { params: { symbol, limit } }).then(r => r.data);

export const fetchLatestPrediction = (symbol) =>
  api.get("/api/predict/latest", { params: { symbol } }).then(r => r.data);

export const fetchMetrics    = () =>
  api.get("/api/metrics").then(r => r.data);

export const fetchAlerts     = (limit = 20) =>
  api.get("/api/alerts",    { params: { limit } }).then(r => r.data);
