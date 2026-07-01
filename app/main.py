"""FastAPI app: exposes /health and (once B3 lands) launches the RabbitMQ consumer on
startup after pre-warming models. Stateless worker (ADR-0002)."""
from fastapi import FastAPI
from . import config

app = FastAPI(title="UW Co-Pilot AI Worker", version="0.1.0")


@app.get("/health")
def health():
    # TODO A3: check Ollama reachability + that MODEL_TEXT/MODEL_VISION are available.
    return {
        "status": "UP",
        "ollama_host": config.OLLAMA_HOST,
        "models": {"text": config.MODEL_TEXT, "vision": config.MODEL_VISION},
        "note": "stub — A3 adds real Ollama/model checks; B3 starts the consumer",
    }


@app.on_event("startup")
async def on_startup():
    # TODO A3: llm_adapter.warm_up()
    # TODO B3: asyncio.create_task(consumer.run())
    pass
