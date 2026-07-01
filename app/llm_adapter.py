"""Single point of contact with the local LLM (Ollama). The ONLY module that knows the
provider — swapping to Claude/GPT/Gemini happens here (ADR-0003).

TODO (C1/C2/C3): implement complete(), vision(), complete_json() with fence-stripping and
one stricter-prompt retry. See .claude/rules/ai-worker-python.md."""
from . import config


def warm_up() -> None:
    """Send a throwaway prompt through each model so cold-load latency is paid at startup.
    TODO (A3): implement using the ollama client against config.MODEL_TEXT / MODEL_VISION."""
    raise NotImplementedError("A3: implement model pre-warm")


def complete(system: str, user: str, model: str = config.MODEL_TEXT) -> str:
    raise NotImplementedError("C1/C3: implement text completion via Ollama")


def vision(system: str, user: str, image_b64: str, model: str = config.MODEL_VISION) -> str:
    raise NotImplementedError("C2: implement vision completion via Ollama")
