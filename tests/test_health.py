from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_all_models_available():
    mock_models = MagicMock()
    mock_models.models = [MagicMock(model="llama3.1:8b"), MagicMock(model="llama3.2-vision:11b")]
    with patch("ollama.list", return_value=mock_models):
        resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "UP"
    assert data["models"]["text"]["available"] is True
    assert data["models"]["vision"]["available"] is True


def test_health_ollama_unreachable():
    with patch("ollama.list", side_effect=Exception("connection refused")):
        resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "DEGRADED"


def test_health_model_missing():
    mock_models = MagicMock()
    mock_models.models = [MagicMock(model="llama3.1:8b")]  # vision model missing
    with patch("ollama.list", return_value=mock_models):
        resp = client.get("/health")
    assert resp.json()["status"] == "DEGRADED"
    assert resp.json()["models"]["vision"]["available"] is False
