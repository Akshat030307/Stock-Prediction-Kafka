"""
streaming/kafka_admin.py
─────────────────────────
Creates required Kafka topics if they don't already exist.
Called automatically by producers/consumers on startup.
"""

import os
from dotenv import load_dotenv
from kafka.admin import KafkaAdminClient, NewTopic
from kafka.errors import TopicAlreadyExistsError
from loguru import logger

load_dotenv()

KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
TOPICS = [
    os.getenv("KAFKA_STOCK_TOPIC",      "stock-topic"),
    os.getenv("KAFKA_NEWS_TOPIC",        "news-topic"),
    os.getenv("KAFKA_PREDICTION_TOPIC",  "prediction-topic"),
]


def ensure_topics() -> None:
    """Create all required topics with sensible defaults. Idempotent."""
    try:
        admin = KafkaAdminClient(bootstrap_servers=KAFKA_BOOTSTRAP, client_id="admin")
        existing = set(admin.list_topics())
        to_create = [
            NewTopic(name=t, num_partitions=3, replication_factor=1)
            for t in TOPICS if t not in existing
        ]
        if to_create:
            admin.create_topics(to_create)
            for t in to_create:
                logger.info(f"Created topic: {t.name}")
        else:
            logger.debug("All topics already exist")
        admin.close()
    except TopicAlreadyExistsError:
        pass   # race condition — another process created them first, fine
    except Exception as exc:
        # Non-fatal: auto.create.topics.enable=true in docker-compose is fallback
        logger.warning(f"Topic creation warning (non-fatal): {exc}")
