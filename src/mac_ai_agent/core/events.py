from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4


class TaskStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass(frozen=True)
class AgentCommand:
    raw_text: str
    intent: str
    payload: str = ""
    args: dict[str, Any] = field(default_factory=dict)
    command_id: str = field(default_factory=lambda: str(uuid4()))


@dataclass(frozen=True)
class AgentResult:
    command_id: str
    success: bool
    message: str
    data: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class AgentTrace:
    phase: str
    thought: str
    plan: str
    action: str
    observation: str
    verified: bool = False


@dataclass
class AgentTask:
    command: AgentCommand
    task_id: str = field(default_factory=lambda: str(uuid4()))
    status: TaskStatus = TaskStatus.PENDING
    attempts: int = 0
    result: AgentResult | None = None
    traces: list[AgentTrace] = field(default_factory=list)
