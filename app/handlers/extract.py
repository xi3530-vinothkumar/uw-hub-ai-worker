"""EXTRACT handler: submission text -> COPE JSON (confidence + source per field). (C1)"""
from ..llm_adapter import complete_json
from ..prompts.extract import SYSTEM, build_user_prompt


def handle(payload: dict) -> dict:
    text = payload.get("submissionText", "")
    if not text:
        raise ValueError("submissionText is required")
    result = complete_json(SYSTEM, build_user_prompt(text))
    if not isinstance(result, dict):
        raise ValueError(f"Expected dict, got {type(result)}")
    return result
