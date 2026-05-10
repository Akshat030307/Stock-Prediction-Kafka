"""
streaming/consumers/base_consumer.py
──────────────────────────────────────
Shared KafkaConsumer wrapper with JSON deserialisation and graceful shutdown.
"""

import json
import os
import signal
from typing import Callable

from kafka import KafkaConsumer
from kafka.errors import KafkaError
from loguru import logger

from streaming.kafka_admin import ensure_topics


class BaseConsumer:
    def __init__(self, topics: list[str], group_id: str,
                 bootstrap_servers: str | None = None):
        self.topics    = topics
        self.group_id  = group_id
        self.bootstrap = bootstrap_servers or os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
        self._running  = False
        self._consumer = None

    def _connect(self) -> KafkaConsumer:
        ensure_topics()
        consumer = KafkaConsumer(
            *self.topics,
            bootstrap_servers=self.bootstrap,
            group_id=self.group_id,
            auto_offset_reset="latest",      # start from newest messages
            enable_auto_commit=True,
            auto_commit_interval_ms=1000,
            value_deserializer=lambda b: json.loads(b.decode("utf-8")),
            key_deserializer=lambda b: b.decode("utf-8") if b else None,
            consumer_timeout_ms=1000,        # unblock poll() so we can check _running
        )
        logger.info(f"Consumer [{self.group_id}] subscribed to {self.topics}")
        return consumer

    def run(self, handler: Callable[[str, dict], None]) -> None:
        """
        Poll messages forever, calling handler(topic, message_value) for each.
        Handles SIGINT / SIGTERM gracefully.
        """
        self._running = True
        signal.signal(signal.SIGINT,  self._stop)
        signal.signal(signal.SIGTERM, self._stop)
        self._consumer = self._connect()

        logger.info(f"[{self.group_id}] consumer loop started")
        while self._running:
            try:
                for msg in self._consumer:
                    if not self._running:
                        break
                    try:
                        handler(msg.topic, msg.value)
                    except Exception as exc:
                        logger.error(f"[{self.group_id}] handler error: {exc}")
            except KafkaError as exc:
                logger.error(f"[{self.group_id}] Kafka error: {exc}")

        self._consumer.close()
        logger.info(f"[{self.group_id}] consumer shut down cleanly")

    def _stop(self, *_) -> None:
        logger.info(f"[{self.group_id}] shutdown signal received")
        self._running = False
