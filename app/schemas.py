"""Message envelope + payload schemas — the contract with the Java orchestrator
(docs/LLD.md §3). Keep in sync with the Java message models."""
from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel


class TaskType(str, Enum):
    EXTRACT = "EXTRACT"
    VISION = "VISION"
    NARRATIVE = "NARRATIVE"


class TaskMessage(BaseModel):
    taskId: str
    submissionId: str
    taskType: TaskType
    payload: dict[str, Any]
    retryCount: int = 0


class ResultMessage(BaseModel):
    taskId: str
    submissionId: str
    taskType: TaskType
    status: str                      # "SUCCESS" | "FAILURE"
    payload: Optional[dict[str, Any]] = None
    errorMessage: Optional[str] = None
