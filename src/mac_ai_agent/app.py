import logging
import sys

from PyQt6.QtWidgets import QApplication

from mac_ai_agent.core.config import AppConfig
from mac_ai_agent.core.events import AgentResult
from mac_ai_agent.core.logging_config import configure_logging
from mac_ai_agent.core.runtime import RuntimeState
from mac_ai_agent.memory.memory_manager import MemoryManager
from mac_ai_agent.storage.database import SQLiteDatabase
from mac_ai_agent.ui.main_window import MainWindow


class FallbackController:
    def __init__(self, startup_error: str) -> None:
        self.startup_error = startup_error

    def handle_user_command(self, raw_text: str) -> AgentResult:
        return AgentResult(
            command_id="startup-degraded",
            success=False,
            message=(
                "Agent backend started in degraded mode and cannot execute commands yet.\n"
                f"Startup error: {self.startup_error}"
            ),
            data={"degraded": True, "raw_text": raw_text},
        )


def build_controller(config: AppConfig, runtime_state: RuntimeState | None = None):
    logger = logging.getLogger(__name__)
    try:
        from mac_ai_agent.agent.controller import AgentController

        database = SQLiteDatabase(config.database_path)
        database.initialize()
        memory = MemoryManager(database)
        controller = AgentController(config=config, memory=memory)
        if runtime_state:
            runtime_state.mark_ready()
        return controller
    except Exception as exc:
        logger.exception("app.controller.degraded")
        if runtime_state:
            runtime_state.mark_degraded(str(exc))
        return FallbackController(str(exc))


def main() -> int:
    config = AppConfig.from_env()
    configure_logging(config)

    logger = logging.getLogger(__name__)
    logger.info("Starting %s", config.app_name)

    runtime_state = RuntimeState()
    qt_app = QApplication(sys.argv)
    controller = build_controller(config, runtime_state)
    window = MainWindow(controller=controller, runtime_state=runtime_state)
    if isinstance(controller, FallbackController):
        window.chat_panel.add_system_message(
            "Backend degraded mode is active. See the action log for startup details."
        )
    _show_startup_warnings(window, controller)
    window.show()

    return qt_app.exec()


def _show_startup_warnings(window: MainWindow, controller) -> None:
    react_engine = getattr(controller, "react_engine", None)
    if react_engine is None:
        return

    warnings = []
    automation_error = getattr(getattr(react_engine, "automation", None), "startup_error", None)
    screenshot_error = getattr(getattr(react_engine, "screenshots", None), "startup_error", None)
    ocr_error = getattr(getattr(react_engine, "ocr", None), "startup_error", None)
    for message in (automation_error, screenshot_error, ocr_error):
        if message:
            warnings.append(message)

    if not warnings:
        return

    runtime_state = getattr(window, "runtime_state", None)
    if runtime_state:
        for warning in warnings:
            runtime_state.mark_degraded(warning)

    window.chat_panel.add_system_message("Degraded mode active:\n" + "\n".join(f"- {item}" for item in warnings))
    for warning in warnings:
        window.log_panel.append_message(f"STARTUP WARNING: {warning}")
