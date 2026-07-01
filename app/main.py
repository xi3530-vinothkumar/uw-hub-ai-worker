"""FastAPI app: exposes /health and launches the RabbitMQ consumer on startup after
pre-warming models. Stateless worker (ADR-0002)."""
import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from . import config
from . import llm_adapter
from . import consumer as consumer_module

logger = logging.getLogger(__name__)

_consumer_task: asyncio.Task | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _consumer_task
    try:
        await asyncio.to_thread(llm_adapter.warm_up)
        logger.info("Models pre-warmed")
    except Exception as e:
        logger.warning(f"Pre-warm failed (non-fatal): {e}")

    _consumer_task = asyncio.create_task(consumer_module.run(), name="rabbitmq-consumer")
    logger.info("RabbitMQ consumer task created")

    try:
        yield
    finally:
        if _consumer_task and not _consumer_task.done():
            _consumer_task.cancel()
            try:
                await _consumer_task
            except (asyncio.CancelledError, Exception):
                pass
        logger.info("Consumer task stopped")


app = FastAPI(title="UW Co-Pilot AI Worker", version="0.1.0", lifespan=lifespan)


@app.get("/health")
def health():
    models = llm_adapter._ollama_models()
    text_ok = config.MODEL_TEXT in models
    vision_ok = config.MODEL_VISION in models
    ollama_up = len(models) > 0
    status = "UP" if (ollama_up and text_ok and vision_ok) else "DEGRADED"
    return {
        "status": status,
        "ollama_host": config.OLLAMA_HOST,
        "models": {
            "text": {"name": config.MODEL_TEXT, "available": text_ok},
            "vision": {"name": config.MODEL_VISION, "available": vision_ok},
        },
    }
