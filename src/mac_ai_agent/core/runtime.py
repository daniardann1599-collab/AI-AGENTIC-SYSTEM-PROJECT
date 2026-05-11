from dataclasses import dataclass, field


@dataclass
class RuntimeState:
    status: str = "starting"
    degraded: bool = False
    warnings: list[str] = field(default_factory=list)

    def mark_ready(self) -> None:
        self.status = "ready"

    def mark_degraded(self, warning: str) -> None:
        self.status = "degraded"
        self.degraded = True
        self.warnings.append(warning)

    def mark_running(self) -> None:
        self.status = "running"

    def mark_idle(self) -> None:
        self.status = "degraded" if self.degraded else "ready"

    def mark_shutting_down(self) -> None:
        self.status = "shutting_down"
