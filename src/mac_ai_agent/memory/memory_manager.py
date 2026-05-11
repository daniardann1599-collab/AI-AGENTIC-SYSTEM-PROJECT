import json
import logging
from pathlib import Path
from typing import Any

from mac_ai_agent.core.events import AgentCommand, AgentResult, AgentTask
from mac_ai_agent.storage.database import SQLiteDatabase


logger = logging.getLogger(__name__)
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".bmp", ".tiff"}


class MemoryManager:
    def __init__(self, database: SQLiteDatabase) -> None:
        self.database = database
        self.conversation_id = self.start_conversation("Desktop agent session")

    def start_conversation(self, title: str) -> int:
        logger.info("memory.conversation.start", extra={"title": title})
        return self.database.execute(
            "INSERT INTO conversations (title) VALUES (?)",
            (title,),
        )

    def add_conversation_message(
        self,
        role: str,
        content: str,
        command_id: str | None = None,
    ) -> None:
        self.database.execute(
            """
            INSERT INTO conversation_messages (conversation_id, role, content, command_id)
            VALUES (?, ?, ?, ?)
            """,
            (self.conversation_id, role, content, command_id),
        )
        self.database.execute(
            "UPDATE conversations SET updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (self.conversation_id,),
        )

    def remember_text(self, key: str, value: str) -> None:
        logger.info("memory.record.write", extra={"key": key})
        self.database.execute(
            "INSERT INTO memory_records (key, value) VALUES (?, ?)",
            (key, value),
        )

    def remember_result(self, command: AgentCommand, result: AgentResult) -> None:
        self.database.execute(
            """
            INSERT INTO agent_events (command_id, intent, raw_text, success, message)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                command.command_id,
                command.intent,
                command.raw_text,
                int(result.success),
                result.message,
            ),
        )
        self.remember_text(command.intent, result.message)
        self.log_recent_action(
            command_id=command.command_id,
            action_type=command.intent,
            description=result.message,
            success=result.success,
        )
        self._store_screenshot_references(command.command_id, result.data)
        if command.intent == "workflow":
            self.log_workflow_run(
                workflow_name=command.payload or "unknown",
                command_id=command.command_id,
                status="succeeded" if result.success else "failed",
                summary=result.message,
            )

    def log_task_start(self, task: AgentTask) -> None:
        logger.info("memory.task.start", extra={"task_id": task.task_id})
        self.database.execute(
            """
            INSERT INTO task_logs (task_id, command_id, intent, payload, status)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                task.task_id,
                task.command.command_id,
                task.command.intent,
                json.dumps(task.command.payload) if isinstance(task.command.payload, (dict, list)) else str(task.command.payload or ""),
                task.status.value,
            ),
        )

    def log_task_finish(self, task: AgentTask) -> None:
        result = task.result
        self.database.execute(
            """
            UPDATE task_logs
            SET status = ?, message = ?, data_json = ?, finished_at = CURRENT_TIMESTAMP
            WHERE task_id = ?
            """,
            (
                task.status.value,
                str(result.message) if result and result.message is not None else "",
                self._json(result.data if result else {}),
                task.task_id,
            ),
        )

    def log_workflow_run(
        self,
        workflow_name: str,
        command_id: str,
        status: str,
        summary: str,
    ) -> None:
        logger.info(
            "memory.workflow.write",
            extra={"workflow": workflow_name, "status": status},
        )
        self.database.execute(
            """
            INSERT INTO workflow_runs (workflow_name, command_id, status, summary)
            VALUES (?, ?, ?, ?)
            """,
            (workflow_name, command_id, status, summary),
        )

    def log_recent_action(
        self,
        command_id: str,
        action_type: str,
        description: str,
        success: bool,
    ) -> None:
        self.database.execute(
            """
            INSERT INTO recent_actions (command_id, action_type, description, success)
            VALUES (?, ?, ?, ?)
            """,
            (command_id, action_type, description[:1_000], int(success)),
        )

    def remember_screenshot(
        self,
        command_id: str,
        path: str,
        source: str = "agent_result",
        note: str | None = None,
    ) -> None:
        self.database.execute(
            """
            INSERT INTO screenshot_references (command_id, path, source, note)
            VALUES (?, ?, ?, ?)
            """,
            (command_id, path, source, note),
        )

    def recent_memories(self, limit: int = 10) -> list[dict[str, Any]]:
        rows = self.database.fetch_all(
            """
            SELECT key, value, created_at
            FROM memory_records
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        )
        return [dict(row) for row in rows]

    def conversation_history(self, limit: int = 20) -> list[dict[str, Any]]:
        rows = self.database.fetch_all(
            """
            SELECT role, content, command_id, created_at
            FROM conversation_messages
            WHERE conversation_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (self.conversation_id, limit),
        )
        return list(reversed([dict(row) for row in rows]))

    def recent_actions(self, limit: int = 10) -> list[dict[str, Any]]:
        rows = self.database.fetch_all(
            """
            SELECT action_type, description, success, created_at
            FROM recent_actions
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        )
        return [dict(row) for row in rows]

    def workflow_history(self, limit: int = 10) -> list[dict[str, Any]]:
        rows = self.database.fetch_all(
            """
            SELECT workflow_name, status, summary, created_at
            FROM workflow_runs
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        )
        return [dict(row) for row in rows]

    def screenshot_history(self, limit: int = 10) -> list[dict[str, Any]]:
        rows = self.database.fetch_all(
            """
            SELECT path, source, note, created_at
            FROM screenshot_references
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        )
        return [dict(row) for row in rows]

    def task_history(self, limit: int = 20) -> list[dict[str, Any]]:
        rows = self.database.fetch_all(
            """
            SELECT task_id, intent, payload, status, message, started_at, finished_at
            FROM task_logs
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        )
        return [dict(row) for row in rows]

    def context_snapshot(self) -> dict[str, Any]:
        return {
            "conversation": self.conversation_history(limit=8),
            "recent_actions": self.recent_actions(limit=8),
            "workflows": self.workflow_history(limit=5),
            "screenshots": self.screenshot_history(limit=5),
            "memories": self.recent_memories(limit=8),
        }

    def _store_screenshot_references(self, command_id: str, data: dict[str, Any]) -> None:
        for path in self._find_image_paths(data):
            self.remember_screenshot(command_id, path)

    def _find_image_paths(self, value: Any) -> list[str]:
        paths: list[str] = []
        if isinstance(value, dict):
            for item in value.values():
                paths.extend(self._find_image_paths(item))
        elif isinstance(value, list):
            for item in value:
                paths.extend(self._find_image_paths(item))
        elif isinstance(value, str):
            suffix = Path(value).suffix.lower()
            if suffix in IMAGE_SUFFIXES:
                paths.append(value)
        return sorted(set(paths))

    @staticmethod
    def _json(data: dict[str, Any]) -> str:
        return json.dumps(data, default=str, ensure_ascii=False)
