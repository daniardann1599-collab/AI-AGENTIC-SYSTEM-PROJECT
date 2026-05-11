from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any


class AutomationStatus(StrEnum):
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    BLOCKED = "blocked"


@dataclass(frozen=True)
class ScreenRegion:
    x: int
    y: int
    width: int
    height: int


@dataclass(frozen=True)
class AutomationResult:
    status: AutomationStatus
    message: str
    data: dict[str, Any] = field(default_factory=dict)

    @property
    def success(self) -> bool:
        return self.status == AutomationStatus.SUCCEEDED


@dataclass(frozen=True)
class AutomationAction:
    name: str
    description: str
    args: tuple[Any, ...] = ()
    kwargs: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ScreenshotResult:
    path: Path
    region: ScreenRegion | None = None
