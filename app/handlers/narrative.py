"""NARRATIVE handler: fixed score+context -> prose + pricing guidance. C3.
Failure here must NOT fail the submission (Java substitutes a template).
The handler catches all exceptions and returns a template result so the consumer
can publish a result message and reach DECIDED — never FAILED_AI."""

from ..llm_adapter import complete_json
from ..prompts.narrative import SYSTEM, build_user_prompt
import logging

logger = logging.getLogger(__name__)


def handle(payload: dict) -> dict:
    score = int(payload.get("compositeScore", 50))
    recommendation = payload.get("recommendation", "Refer")
    try:
        result = complete_json(SYSTEM, build_user_prompt(score, recommendation))
        if not result.get("narrative"):
            raise ValueError("empty narrative")
        return result
    except Exception as e:
        logger.warning(f"Narrative generation failed: {e} — returning template")
        # return partial result; Java will use template fallback if this reaches DLQ
        return {
            "narrative": (
                f"Property presents {recommendation.lower()}-level risk (score {score}/100). "
                "Detailed analysis pending manual review."
            ),
            "pricing_guidance": "Standard rate — manual review recommended",
        }
