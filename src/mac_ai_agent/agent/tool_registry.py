from collections.abc import Callable
from dataclasses import dataclass
import logging

from mac_ai_agent.core.events import AgentCommand, AgentResult


logger = logging.getLogger(__name__)
ToolHandler = Callable[[AgentCommand], AgentResult]


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    handler: ToolHandler


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolSpec] = {}

    def register(self, name: str, description: str, handler: ToolHandler) -> None:
        logger.info("tool.register", extra={"tool": name})
        self._tools[name] = ToolSpec(
            name=name,
            description=description,
            handler=handler,
        )

    def get(self, name: str) -> ToolSpec | None:
        return self._tools.get(name)

    def names(self) -> list[str]:
        return sorted(self._tools)

    def describe_tools(self) -> str:
        lines = [
            f"/{tool.name}: {tool.description}"
            for tool in sorted(self._tools.values(), key=lambda item: item.name)
        ]
        return "\n".join(lines)
