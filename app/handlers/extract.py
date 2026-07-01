"""EXTRACT handler: submission text -> COPE JSON (confidence + source per field).
TODO (C1). Validate output against a pydantic COPE schema before returning."""
def handle(payload: dict) -> dict:
    raise NotImplementedError("C1: extraction handler")
