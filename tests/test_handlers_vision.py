"""Unit tests for the VISION handler (C2).

The handler calls ``llm_vision`` (Ollama vision model) via the adapter, parses
the JSON with one stricter retry, and guarantees the shape of the result
(``condition_score``, ``summary``, ``findings`` list). Ollama is never touched:
``llm_vision`` is patched at its import site in the handler module
(``from ..llm_adapter import vision as llm_vision``).
"""
import json
from unittest.mock import patch

import pytest

from app.handlers import vision


def test_vision_success(sample_vision_payload):
    raw = json.dumps(
        {
            "condition_score": 72,
            "summary": "Roof in good condition, minor wear.",
            "findings": ["intact roof", "clean gutters"],
        }
    )
    with patch("app.handlers.vision.llm_vision", return_value=raw) as mock_v:
        result = vision.handle(sample_vision_payload)

    mock_v.assert_called_once()
    assert isinstance(result, dict)
    assert result["condition_score"] == 72
    assert result["summary"] == "Roof in good condition, minor wear."
    assert isinstance(result["findings"], list)
    assert "intact roof" in result["findings"]


def test_vision_missing_imagebase64():
    with pytest.raises(ValueError, match="imageBase64"):
        vision.handle({})


def test_vision_parse_failure_returns_fallback(sample_vision_payload):
    # Both the initial call and the stricter retry return unparseable text ->
    # the handler must degrade gracefully to a fallback dict, not raise.
    with patch(
        "app.handlers.vision.llm_vision",
        side_effect=["this is not json", "still not json {{{"],
    ):
        result = vision.handle(sample_vision_payload)

    assert isinstance(result, dict)
    assert isinstance(result["findings"], list)
    assert "condition_score" in result
    assert "summary" in result


def test_vision_missing_keys_filled(sample_vision_payload):
    # Model returns only a summary -> handler backfills condition_score + findings.
    raw = json.dumps({"summary": "Partial assessment only."})
    with patch("app.handlers.vision.llm_vision", return_value=raw):
        result = vision.handle(sample_vision_payload)

    assert "condition_score" in result
    assert "findings" in result
    assert isinstance(result["findings"], list)
    assert result["summary"] == "Partial assessment only."


def test_vision_findings_not_list_coerced(sample_vision_payload):
    # Model returns findings as a string -> handler coerces to a list.
    raw = json.dumps(
        {"condition_score": 40, "summary": "ok", "findings": "cracked wall"}
    )
    with patch("app.handlers.vision.llm_vision", return_value=raw):
        result = vision.handle(sample_vision_payload)

    assert isinstance(result["findings"], list)
