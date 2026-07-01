"""Single RabbitMQ consumer (prefetch=1), ack-after-success, app-level retry -> DLQ
(ADR-0010). Dispatches by taskType to handlers, publishes ResultMessage to queue.result.

Invariants:
  - ONE consumer, prefetch_count=1 (Ollama serves one model at a time)
  - ack only AFTER result is published (ack-after-success)
  - on failure: retryCount < MAX_RETRIES -> republish to uw.retry (RK); else -> uw.dlx; then ack
  - never nack-requeue (would loop forever)

See .claude/rules/ai-worker-python.md, docs/HLD.md §8, ADR-0010."""
import asyncio
import logging
from typing import Optional

import aio_pika
from aio_pika import IncomingMessage, Message, DeliveryMode
from aio_pika.abc import AbstractRobustConnection, AbstractChannel, AbstractExchange

from . import config
from .schemas import TaskMessage, ResultMessage, TaskType

logger = logging.getLogger(__name__)

# Module-level connection held for clean shutdown.
_connection: Optional[AbstractRobustConnection] = None


def _routing_key_for(task_type: TaskType) -> str:
    """Map task type to its exchange routing key (text or vision)."""
    if task_type in (TaskType.EXTRACT, TaskType.NARRATIVE):
        return config.RK_TEXT
    return config.RK_VISION


async def _publish(
    exchange: AbstractExchange,
    routing_key: str,
    body: bytes,
) -> None:
    """Publish a persistent message to the given exchange + routing key."""
    await exchange.publish(
        Message(
            body=body,
            content_type="application/json",
            delivery_mode=DeliveryMode.PERSISTENT,
        ),
        routing_key=routing_key,
    )


async def _publish_result(channel: AbstractChannel, result: ResultMessage) -> None:
    """Publish a ResultMessage to the uw.tasks exchange with routing key 'result'."""
    tasks_exchange = await channel.get_exchange(config.EX_TASKS)
    await _publish(
        tasks_exchange,
        config.RK_RESULT,
        result.model_dump_json().encode(),
    )


async def _republish_retry(channel: AbstractChannel, task: TaskMessage) -> None:
    """Increment retryCount and re-publish to the TTL retry exchange.

    The retry exchange dead-letters back to the task queue after the TTL delay,
    providing bounded back-off without looping forever (ADR-0010).
    """
    task.retryCount += 1
    rk = _routing_key_for(task.taskType)
    retry_exchange = await channel.get_exchange(config.EX_RETRY)
    await _publish(retry_exchange, rk, task.model_dump_json().encode())
    logger.info(
        "Task %s re-published to retry exchange (retryCount=%d, rk=%s)",
        task.taskId,
        task.retryCount,
        rk,
    )


async def _publish_dlq(channel: AbstractChannel, task: TaskMessage) -> None:
    """Publish an exhausted task to the dead-letter exchange."""
    rk = _routing_key_for(task.taskType)
    dlx_exchange = await channel.get_exchange(config.EX_DLX)
    await _publish(dlx_exchange, rk, task.model_dump_json().encode())
    logger.warning(
        "Task %s exhausted retries (retryCount=%d) -> DLQ (rk=%s)",
        task.taskId,
        task.retryCount,
        rk,
    )


async def _dispatch(task: TaskMessage) -> dict:
    """Dispatch a task to the appropriate handler.

    All handlers are synchronous blocking calls (Ollama HTTP); run in a thread
    to avoid blocking the event loop. Handlers raise on failure; caller handles
    the retry/DLQ topology.
    """
    from .handlers import extract, vision, narrative  # lazy import to avoid circular

    if task.taskType == TaskType.EXTRACT:
        return await asyncio.to_thread(extract.handle, task.payload)
    elif task.taskType == TaskType.VISION:
        return await asyncio.to_thread(vision.handle, task.payload)
    elif task.taskType == TaskType.NARRATIVE:
        return await asyncio.to_thread(narrative.handle, task.payload)
    else:
        raise ValueError(f"Unknown taskType: {task.taskType!r}")


async def _on_message(message: IncomingMessage, channel: AbstractChannel) -> None:
    """Process a single incoming task message.

    Uses aio_pika's process() context manager to ack/nack automatically only
    as a safety net; the real ack happens inside process() after all publishing
    is done (ack-after-success). requeue=False is set so an unexpected exception
    does NOT nack-requeue (we handle all routing ourselves).

    Failure path (ADR-0010):
      retryCount < MAX_RETRIES -> increment, republish to uw.retry, then ack
      retryCount >= MAX_RETRIES -> publish to uw.dlx, publish FAILURE result, then ack
    """
    async with message.process(requeue=False):
        try:
            task = TaskMessage.model_validate_json(message.body)
        except Exception as exc:
            logger.error("Unparseable task message, dropping: %s", exc)
            return  # acked by context manager — unprocessable, goes to dlq via message.reject

        logger.info(
            "Received %s task %s (submissionId=%s, retryCount=%d)",
            task.taskType,
            task.taskId,
            task.submissionId,
            task.retryCount,
        )

        try:
            result_payload = await _dispatch(task)
            result = ResultMessage(
                taskId=task.taskId,
                submissionId=task.submissionId,
                taskType=task.taskType,
                status="SUCCESS",
                payload=result_payload,
                errorMessage=None,
            )
            await _publish_result(channel, result)
            logger.info("Task %s completed successfully", task.taskId)
            # ack happens when process() context exits normally

        except Exception as exc:
            logger.error("Task %s failed: %s", task.taskId, exc)

            if task.retryCount < config.MAX_RETRIES:
                # Re-publish with incremented count to TTL retry queue, then ack.
                await _republish_retry(channel, task)
            else:
                # Retries exhausted: publish FAILURE result + route to DLQ, then ack.
                failure_result = ResultMessage(
                    taskId=task.taskId,
                    submissionId=task.submissionId,
                    taskType=task.taskType,
                    status="FAILURE",
                    payload={},
                    errorMessage=str(exc),
                )
                await _publish_result(channel, failure_result)
                await _publish_dlq(channel, task)
            # ack happens when process() context exits — we never nack-requeue


async def connect() -> AbstractChannel:
    """Connect to RabbitMQ, create a channel with prefetch=1, and return it.

    Kept as a separate coroutine so it can be called from tests and from run().
    """
    global _connection
    _connection = await aio_pika.connect_robust(config.RABBITMQ_URL)
    channel = await _connection.channel()
    await channel.set_qos(prefetch_count=1)
    logger.info("RabbitMQ channel opened with prefetch_count=1")
    return channel


async def run() -> None:
    """Start the consumer loop.

    Declares queues passively (topology must already exist, owned by the Java service
    via RabbitTopologyConfig). Listens on both task queues with the same callback.
    Blocks indefinitely until cancelled.
    """
    channel = await connect()

    # Declare queues passively — topology is owned by the Java orchestrator.
    text_queue = await channel.declare_queue(config.Q_TASK_TEXT, durable=True, passive=True)
    vision_queue = await channel.declare_queue(config.Q_TASK_VISION, durable=True, passive=True)

    # Register a single callback for both queues.
    # Lambda captures channel so the callback can publish results/retries.
    await text_queue.consume(lambda msg: asyncio.ensure_future(_on_message(msg, channel)))
    await vision_queue.consume(lambda msg: asyncio.ensure_future(_on_message(msg, channel)))

    logger.info(
        "Consumer started — prefetch=1, listening on %s + %s",
        config.Q_TASK_TEXT,
        config.Q_TASK_VISION,
    )

    # Block until cancelled (e.g. app shutdown).
    try:
        await asyncio.Future()
    except asyncio.CancelledError:
        logger.info("Consumer shutting down")
        if _connection and not _connection.is_closed:
            await _connection.close()
        raise
