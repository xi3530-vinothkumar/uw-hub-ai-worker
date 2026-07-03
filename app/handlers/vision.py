"""VISION handler: image -> findings + condition score (C2)."""
import json

from ..llm_adapter import vision as llm_vision, _strip_fences
from ..prompts.vision import SYSTEM


def handle(payload: dict) -> dict:
    image_b64 = payload.get("imageBase64", "")
    if not image_b64:
        raise ValueError("imageBase64 required")

    # Tolerate a full data URI (data:image/png;base64,<payload>) — Ollama
    # accepts only the raw base64 payload.
    if image_b64.startswith("data:") and "," in image_b64:
        image_b64 = image_b64.split(",", 1)[1]

    raw = llm_vision(SYSTEM, "Analyze this property image.", image_b64)

    try:
        result = json.loads(_strip_fences(raw))
    except json.JSONDecodeError:
        # One stricter retry before giving up
        raw2 = llm_vision(
            SYSTEM,
            "Analyze this property image. Return ONLY a valid JSON object. No markdown, no explanation.",
            image_b64,
        )
        try:
            result = json.loads(_strip_fences(raw2))
        except json.JSONDecodeError:
            result = {"condition_score": None, "summary": "Parse error", "findings": []}

    # Ensure required keys are present and findings is a list
    if not isinstance(result.get("findings"), list):
        result["findings"] = []
    if "condition_score" not in result:
        result["condition_score"] = None
    if "summary" not in result:
        result["summary"] = "Unable to assess"

    # Contract with the Java orchestrator (handleVisionResult): the result must
    # echo the task's photoId so the photo row can be matched, and the score is
    # read from the camelCase key.
    result["photoId"] = payload.get("photoId", "")
    result["conditionScore"] = result.get("condition_score")

    return result
