from dataclasses import dataclass, field
from enum import StrEnum


class WorkflowStatus(StrEnum):
    READY = "ready"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


@dataclass(frozen=True)
class WorkflowStep:
    name: str
    instruction: str
    intent: str = "desktop"
    payload: str = ""


@dataclass(frozen=True)
class Workflow:
    name: str
    description: str
    steps: list[WorkflowStep] = field(default_factory=list)


@dataclass
class WorkflowExecutionState:
    workflow_name: str
    status: WorkflowStatus = WorkflowStatus.READY
    current_step_index: int = 0
    completed_steps: list[str] = field(default_factory=list)
    failed_step: str | None = None
    observations: list[str] = field(default_factory=list)
