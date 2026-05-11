from pathlib import Path

from mac_ai_agent.agent.controller import AgentController
from mac_ai_agent.core.config import AppConfig
from mac_ai_agent.memory.memory_manager import MemoryManager
from mac_ai_agent.storage.database import SQLiteDatabase


def _config(tmp_path: Path) -> AppConfig:
    return AppConfig(
        app_name="test",
        app_env="test",
        log_level="INFO",
        data_dir=tmp_path,
        log_dir=tmp_path,
        database_path=tmp_path / "agent.sqlite3",
        screenshot_dir=tmp_path / "screenshots",
        ollama_host="http://localhost:11434",
        ollama_model="llama3.1",
        tesseract_cmd=None,
        playwright_headless=True,
        max_react_iterations=1,
        max_tasks_per_request=5,
    )


def _controller(tmp_path: Path) -> AgentController:
    config = _config(tmp_path)
    database = SQLiteDatabase(config.database_path)
    database.initialize()
    return AgentController(config, MemoryManager(database))


def test_controller_blocks_dangerous_command(tmp_path: Path) -> None:
    result = _controller(tmp_path).handle_user_command("sudo rm -rf /")

    assert not result.success
    assert "Blocked by safety policy" in result.message


def test_controller_requires_confirmation_for_click(tmp_path: Path) -> None:
    controller = _controller(tmp_path)
    result = controller.handle_user_command("click 400 300")

    assert not result.success
    assert result.data["confirmation_required"] is True
    assert result.data["confirmation_id"] in controller.pending_confirmations


def test_controller_interrupt_clears_confirmations(tmp_path: Path) -> None:
    controller = _controller(tmp_path)
    controller.handle_user_command("click 400 300")

    result = controller.handle_user_command("/interrupt")

    assert result.success
    assert controller.pending_confirmations == {}
