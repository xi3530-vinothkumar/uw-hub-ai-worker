from unittest.mock import patch, MagicMock
import pytest
from app import llm_adapter, config


def test_warm_up_success():
    mock_resp = MagicMock()
    with patch("ollama.generate", return_value=mock_resp) as mock_gen:
        llm_adapter.warm_up()
    assert mock_gen.call_count == 2


def test_warm_up_failure_raises():
    with patch("ollama.generate", side_effect=Exception("timeout")):
        with pytest.raises(RuntimeError, match="Failed to warm up"):
            llm_adapter.warm_up()


def test_complete_returns_response():
    mock_resp = MagicMock(response="test output")
    with patch("ollama.generate", return_value=mock_resp):
        result = llm_adapter.complete("sys", "user")
    assert result == "test output"
