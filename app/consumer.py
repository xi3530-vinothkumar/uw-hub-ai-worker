"""Single RabbitMQ consumer (prefetch=1), ack-after-success, app-level retry -> DLQ
(ADR-0010). Dispatches by taskType to handlers, publishes ResultMessage to queue.result.

TODO (B3): implement connect + consume loop + retry topology. Invariants (do not break):
  - one consumer, prefetch_count=1 (Ollama serves one model at a time)
  - ack only AFTER publishing the result
  - on failure: retryCount<MAX -> republish to uw.retry (RK); else -> uw.dlx (RK); then ack
See .claude/rules/ai-worker-python.md, docs/HLD.md §8."""
from . import config  # noqa: F401


async def run() -> None:
    raise NotImplementedError("B3: implement the prefetch=1 consumer + retry/DLQ logic")
