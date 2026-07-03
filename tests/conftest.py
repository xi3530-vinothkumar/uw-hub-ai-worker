"""Shared pytest fixtures for AI worker handler tests."""
import pytest


@pytest.fixture
def sample_extract_payload() -> dict:
    return {
        "submissionText": "Commercial property at 100 Main St, FR construction, TIV $1M"
    }


@pytest.fixture
def sample_extract_response() -> dict:
    """A well-formed COPE extraction result as complete_json would return it."""
    return {
        "construction_type": "FR",
        "year_built": 1998,
        "occupancy_type": "office",
        "total_insured_value": 1000000,
        "address": "100 Main St",
        "confidences": {
            "construction_type": 0.95,
            "year_built": 0.60,
            "occupancy_type": 0.88,
            "total_insured_value": 0.90,
            "address": 0.99,
        },
        "source_snippets": {
            "construction_type": "FR construction",
            "total_insured_value": "TIV $1M",
            "address": "100 Main St",
        },
    }


@pytest.fixture
def sample_vision_payload() -> dict:
    return {
        "imageBase64": (
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk"
            "+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
        ),
        "photoId": "test-photo-id",
    }


@pytest.fixture
def sample_narrative_payload() -> dict:
    return {"compositeScore": "15", "recommendation": "Accept"}
