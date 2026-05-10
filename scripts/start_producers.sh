#!/usr/bin/env bash
# scripts/start_producers.sh — Start both data producers

set -e
cd "$(dirname "$0")/.."

echo "▶ Starting stock producer…"
python -m streaming.producers.stock_producer &
STOCK_PID=$!

echo "▶ Starting news producer…"
python -m streaming.producers.news_producer &
NEWS_PID=$!

echo "Producers running: stock=$STOCK_PID  news=$NEWS_PID"
echo "Press Ctrl+C to stop both."

trap "kill $STOCK_PID $NEWS_PID 2>/dev/null; echo 'Producers stopped.'" INT TERM
wait
