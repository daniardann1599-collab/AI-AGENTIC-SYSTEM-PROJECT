from pathlib import Path

from mac_ai_agent.core.events import AgentCommand, AgentResult, AgentTask, TaskStatus
from mac_ai_agent.memory.memory_manager import MemoryManager
from mac_ai_agent.storage.database import SQLiteDatabase


def test_memory_manager_persists_context(tmp_path: Path) -> None:
    database = SQLiteDatabase(tmp_path / "agent.sqlite3")
    database.initialize()
    memory = MemoryManager(database)

    command = AgentCommand(raw_text="screenshot", intent="screenshot", payload="")
    task = AgentTask(command=command)
    task.status = TaskStatus.RUNNING
    memory.add_conversation_message("user", command.raw_text, command.command_id)
    memory.log_task_start(task)

    result = AgentResult(
        command_id=command.command_id,
        success=True,
        message="Screenshot saved.",
        data={"path": "/tmp/example.png"},
    )
    task.result = result
    task.status = TaskStatus.SUCCEEDED
    memory.log_task_finish(task)
    memory.remember_result(command, result)
    memory.add_conversation_message("assistant", result.message, result.command_id)

    snapshot = memory.context_snapshot()

    assert snapshot["conversation"][-1]["role"] == "assistant"
    assert snapshot["recent_actions"][0]["action_type"] == "screenshot"
    assert snapshot["screenshots"][0]["path"] == "/tmp/example.png"
    assert memory.task_history(limit=1)[0]["status"] == "succeeded"
