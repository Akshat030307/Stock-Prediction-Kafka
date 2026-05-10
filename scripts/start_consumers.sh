#!/usr/bin/env bash
# scripts/start_consumers.sh — Start all three Kafka consumers

set -e
cd "$(dirname "$0")/.."

echo "▶ Starting sentiment consumer (loads DistilBERT on first start)…"
python -m streaming.consumers.sentiment_consumer &
SENT_PID=$!

echo "▶ Starting prediction consumer…"
python -m streaming.consumers.prediction_consumer &
PRED_PID=$!

echo "▶ Starting monitor consumer…"
python -m streaming.consumers.monitor_consumer &
MON_PID=$!

echo "Consumers: sentiment=$SENT_PID  prediction=$PRED_PID  monitor=$MON_PID"
echo "Press Ctrl+C to stop all."

trap "kill $SENT_PID $PRED_PID $MON_PID 2>/dev/null; echo 'Consumers stopped.'" INT TERM
wait
