"""Unit tests for the EXTRACT handler (C1).

The handler validates input, delegates to the LLM adapter's ``complete_json``,
and enforces that a dict came back. Ollama is never touched — ``complete_json``
is patched at its import site in the handler module.
"""
import json
from unittest.mock import patch

import pytest

from app.handlers import extract


def test_extract_success(sample_extract_payload, sample_extract_response):
    with patch(
        "app.handlers.extract.complete_json",
        return_value=sample_extract_response,
    ) as mock_llm:
        result = extract.handle(sample_extract_payload)

    mock_llm.assert_called_once()
    assert isinstance(result, dict)
    assert "construction_type" in result
    assert result["construction_type"] == "FR"


def test_extract_missing_submission_text():
    with pytest.raises(ValueError, match="submissionText"):
        extract.handle({})


def test_extract_empty_text():
    with pytest.raises(ValueError, match="submissionText"):
        extract.handle({"submissionText": ""})


def test_extract_non_dict_response(sample_extract_payload):
    # complete_json returns a JSON array -> handler must reject it.
    with patch("app.handlers.extract.complete_json", return_value=["not", "a", "dict"]):
        with pytest.raises(ValueError):
            extract.handle(sample_extract_payload)


def test_extract_llm_failure_propagates(sample_extract_payload):
    # A parse failure inside the adapter surfaces as JSONDecodeError; the handler
    # does not swallow it (retry/DLQ is the consumer's job).
    err = json.JSONDecodeError("Expecting value", "", 0)
    with patch("app.handlers.extract.complete_json", side_effect=err):
        with pytest.raises(json.JSONDecodeError):
            extract.handle(sample_extract_payload)
