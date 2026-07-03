"""Unit tests for the NARRATIVE handler (C3).

Invariant (CLAUDE.md #4): narrative is cosmetic. Generation failure must NEVER
raise out of the handler — it returns a template result so the pipeline still
reaches DECIDED, never FAILED_AI. ``complete_json`` is patched at its import
site in the handler module (``from ..llm_adapter import complete_json``).
"""
from unittest.mock import patch

from app.handlers import narrative


def test_narrative_success(sample_narrative_payload):
    with patch(
        "app.handlers.narrative.complete_json",
        return_value={"narrative": "good risk", "pricing_guidance": "standard"},
    ) as mock_llm:
        result = narrative.handle(sample_narrative_payload)

    mock_llm.assert_called_once()
    assert result["narrative"] == "good risk"
    assert result["pricing_guidance"] == "standard"


def test_narrative_llm_failure_returns_template(sample_narrative_payload):
    with patch(
        "app.handlers.narrative.complete_json",
        side_effect=RuntimeError("Ollama exploded"),
    ):
        result = narrative.handle(sample_narrative_payload)

    assert isinstance(result, dict)
    assert "narrative" in result
    assert result["narrative"]  # non-empty template


def test_narrative_never_raises(sample_narrative_payload):
    # Any exception type must be caught — narrative must not kill the pipeline.
    with patch(
        "app.handlers.narrative.complete_json",
        side_effect=Exception("anything"),
    ):
        result = narrative.handle(sample_narrative_payload)  # must not raise

    assert isinstance(result, dict)
    assert "narrative" in result


def test_narrative_empty_narrative_falls_back(sample_narrative_payload):
    # A returned-but-empty narrative is treated as failure -> template fallback.
    with patch(
        "app.handlers.narrative.complete_json",
        return_value={"narrative": "", "pricing_guidance": "x"},
    ):
        result = narrative.handle(sample_narrative_payload)

    assert "narrative" in result
    assert result["narrative"]  # backfilled, not empty


def test_narrative_fallback_contains_recommendation(sample_narrative_payload):
    with patch(
        "app.handlers.narrative.complete_json",
        side_effect=Exception("boom"),
    ):
        result = narrative.handle(sample_narrative_payload)

    text = result["narrative"].lower()
    assert "accept" in text or "15" in text
