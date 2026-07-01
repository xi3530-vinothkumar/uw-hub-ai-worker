"""Single point of contact with the local LLM (Ollama). The ONLY module that knows the
provider — swapping to Claude/GPT/Gemini happens here (ADR-0003)."""
import ollama
from . import config


def warm_up() -> None:
    """Send a throwaway prompt through each model so cold-load latency is paid at startup."""
    for model in [config.MODEL_TEXT, config.MODEL_VISION]:
        try:
            ollama.generate(model=model, prompt="ping", options={"num_predict": 1})
        except Exception as e:
            raise RuntimeError(f"Failed to warm up {model}: {e}") from e


def _ollama_models() -> list[str]:
    try:
        return [m.model for m in ollama.list().models]
    except Exception:
        return []


def complete(system: str, user: str, model: str = config.MODEL_TEXT) -> str:
    resp = ollama.generate(model=model, prompt=user, system=system)
    return resp.response


def vision(system: str, user: str, image_b64: str, model: str = config.MODEL_VISION) -> str:
    resp = ollama.generate(model=model, prompt=user, system=system, images=[image_b64])
    return resp.response


def complete_json(system: str, user: str, model: str = config.MODEL_TEXT) -> str:
    """Request JSON output; callers should still validate/strip fences (C1/C3)."""
    resp = complete(system, user + "\nReturn ONLY valid JSON.", model)
    return resp
