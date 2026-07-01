"""Extraction prompt templates for COPE data extraction (C1)."""

SYSTEM = """You are an expert commercial property underwriting data extractor.
Extract structured COPE (Construction, Occupancy, Protection, Exposure) data from the submission text.
Return ONLY a valid JSON object with these fields (use null if not found, never invent values):
{
  "construction_type": string|null,
  "construction_quality": string|null,
  "year_built": string|null,
  "num_stories": string|null,
  "roof_type": string|null,
  "roof_age": string|null,
  "occupancy_type": string|null,
  "occupancy_description": string|null,
  "sprinklers": string|null,
  "fire_protection_class": string|null,
  "alarm_type": string|null,
  "address": string|null,
  "total_insured_value": string|null,
  "replacement_cost": string|null,
  "confidences": {
    "field_name": float (0.0-1.0 confidence, be honest)
  },
  "source_snippets": {
    "field_name": "exact quote from text that supports this value"
  }
}
"""


def build_user_prompt(submission_text: str) -> str:
    return f"Extract COPE data from this commercial property submission:\n\n{submission_text}"
