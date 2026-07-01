"""Single RabbitMQ consumer (prefetch=1), ack-after-success, app-level retry -> DLQ
(ADR-0010). Dispatches by taskType to handlers, publishes ResultMessage to queue.result.

TODO (B3): implement consume loop + retry topology. Invariants (do not break):
  - one consumer, prefetch_count=1 (Ollama serves one model at a time)
  - ack only AFTER publishing the result
  - on failure: retryCount<MAX -> republish to uw.retry (RK); else -> uw.dlx (RK); then ack
See .claude/rules/ai-worker-python.md, docs/HLD.md §8."""
import aio_pika
import asyncio
import logging
from . import config

logger = logging.getLogger(__name__)
_connection = None
_channel = None


async def connect():
    global _connection, _channel
    _connection = await aio_pika.connect_robust(config.RABBITMQ_URL)
    _channel = await _connection.channel()
    await _channel.set_qos(prefetch_count=1)
    return _channel


async def run() -> None:
    channel = await connect()
    logger.info("RabbitMQ consumer connected (prefetch=1) — B3 will add full dispatch loop")
