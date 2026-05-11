from collections import deque
import logging

from mac_ai_agent.core.events import AgentTask


logger = logging.getLogger(__name__)


class TaskQueue:
    def __init__(self) -> None:
        self._items: deque[AgentTask] = deque()

    def add(self, task: AgentTask) -> None:
        logger.info(
            "task.queue.add",
            extra={
                "task_id": task.task_id,
                "command_id": task.command.command_id,
                "intent": task.command.intent,
            },
        )
        self._items.append(task)

    def pop_next(self) -> AgentTask | None:
        if not self._items:
            return None
        task = self._items.popleft()
        logger.info(
            "task.queue.pop",
            extra={"task_id": task.task_id, "intent": task.command.intent},
        )
        return task

    def clear(self) -> None:
        logger.info("task.queue.clear", extra={"queued_count": len(self._items)})
        self._items.clear()

    def __len__(self) -> int:
        return len(self._items)
