"""Worker configuration from environment. The worker is stateless — no DB, no secrets
beyond connection info. See docs/LLD.md §9, .claude/rules/ai-worker-python.md."""
import os

OLLAMA_HOST   = os.getenv("OLLAMA_HOST", "http://localhost:11434")
MODEL_TEXT    = os.getenv("MODEL_TEXT", "llama3.1:8b")       # extraction + narrative
MODEL_VISION  = os.getenv("MODEL_VISION", "qwen2.5vl:7b")  # photo analysis
MAX_RETRIES   = int(os.getenv("MAX_RETRIES", "3"))
# Ollama context window per request. Server default is 4096, which real extraction
# prompts exceed; both models support 128k. Kept modest for 18 GB unified memory.
NUM_CTX       = int(os.getenv("OLLAMA_NUM_CTX", "8192"))

RABBITMQ_URL  = os.getenv(
    "RABBITMQ_URL",
    "amqp://{u}:{p}@{h}:{port}/".format(
        u=os.getenv("RABBITMQ_USER", "uw"),
        p=os.getenv("RABBITMQ_PASSWORD", "uwpass"),
        h=os.getenv("RABBITMQ_HOST", "localhost"),
        port=os.getenv("RABBITMQ_PORT", "5672"),
    ),
)

# Queue/exchange names — MUST match backend RabbitTopologyConfig.
EX_TASKS, EX_RETRY, EX_DLX = "uw.tasks", "uw.retry", "uw.dlx"
RK_TEXT, RK_VISION, RK_RESULT = "text", "vision", "result"
Q_TASK_TEXT, Q_TASK_VISION = "queue.task.text", "queue.task.vision"
Q_RESULT = "queue.result"
