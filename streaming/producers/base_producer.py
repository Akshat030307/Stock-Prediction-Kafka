"""
streaming/producers/base_producer.py
──────────────────────────────────────
Shared KafkaProducer wrapper with JSON serialisation and retry logic.
"""

import json
import time
from typing import Any

from kafka import KafkaProducer
from kafka.errors import KafkaError, NoBrokersAvailable
from loguru import logger


class BaseProducer:
    MAX_RETRIES   = 5
    RETRY_BACKOFF = 2  # seconds; doubles each attempt

    def __init__(self, bootstrap_servers: str):
        self.bootstrap_servers = bootstrap_servers
        self._producer = self._connect()

    def _connect(self) -> KafkaProducer:
        wait = self.RETRY_BACKOFF
        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                producer = KafkaProducer(
                    bootstrap_servers=self.bootstrap_servers,
                    value_serializer=lambda v: json.dumps(v).encode("utf-8"),
                    key_serializer=lambda k: k.encode("utf-8") if k else None,
                    retries=3,
                    acks="all",
                    compression_type="gzip",
                    linger_ms=50,
                )
                logger.info(f"Producer connected to {self.bootstrap_servers}")
                return producer
            except NoBrokersAvailable:
                logger.warning(f"Kafka not reachable (attempt {attempt}/{self.MAX_RETRIES}). Retrying in {wait}s…")
                if attempt == self.MAX_RETRIES:
                    raise RuntimeError(
                        f"Cannot connect to Kafka at {self.bootstrap_servers}. "
                        "Run: docker compose up -d"
                    )
                time.sleep(wait)
                wait *= 2

    def send(self, topic: str, value: dict[str, Any], key: str | None = None) -> None:
        (
            self._producer.send(topic, value=value, key=key)
            .add_callback(self._on_success, topic=topic)
            .add_errback(self._on_error, topic=topic)
        )

    def flush(self) -> None:
        self._producer.flush()

    def close(self) -> None:
        self._producer.flush(timeout=10)
        self._producer.close()

    @staticmethod
    def _on_success(meta, topic: str) -> None:
        logger.debug(f"✓ [{topic}] partition={meta.partition} offset={meta.offset}")

    @staticmethod
    def _on_error(exc: KafkaError, topic: str) -> None:
        logger.error(f"✗ [{topic}] delivery failed: {exc}")
