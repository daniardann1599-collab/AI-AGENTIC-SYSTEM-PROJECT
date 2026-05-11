from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from PyQt6.QtCore import QThread, Qt
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QSizePolicy,
    QSplitter,
    QStatusBar,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from mac_ai_agent.core.events import AgentResult
from mac_ai_agent.ui.logging_handler import QtLogEmitter, QtLogHandler
from mac_ai_agent.ui.styles import APP_STYLESHEET
from mac_ai_agent.ui.widgets.chat_panel import ChatPanel
from mac_ai_agent.ui.widgets.command_input import CommandInput
from mac_ai_agent.ui.widgets.debug_console import DebugConsole
from mac_ai_agent.ui.widgets.log_panel import LogPanel
from mac_ai_agent.ui.widgets.panel import Panel
from mac_ai_agent.ui.widgets.response_panel import ResponsePanel
from mac_ai_agent.ui.widgets.screenshot_preview import ScreenshotPreview
from mac_ai_agent.ui.widgets.workflow_monitor import WorkflowMonitor
from mac_ai_agent.ui.widgets.reasoning_panel import ReasoningPanel
from mac_ai_agent.ui.workers import CommandWorker


if TYPE_CHECKING:
    from mac_ai_agent.agent.controller import AgentController
    from mac_ai_agent.core.runtime import RuntimeState


logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    def __init__(self, controller: AgentController, runtime_state: RuntimeState | None = None) -> None:
        super().__init__()
        self.controller = controller
        self.runtime_state = runtime_state
        self.worker_thread: QThread | None = None
        self.worker: CommandWorker | None = None

        self.log_emitter = QtLogEmitter()
        self.log_handler = QtLogHandler(self.log_emitter)
        self.log_handler.setLevel(logging.INFO)
        logging.getLogger().addHandler(self.log_handler)

        self.setWindowTitle("macOS Autonomous AI Operator")
        self.resize(1280, 820)
        self.setMinimumSize(980, 640)
        self.setStyleSheet(APP_STYLESHEET)

        self.chat_panel = ChatPanel()
        self.command_input = CommandInput()
        self.response_panel = ResponsePanel()
        self.screenshot_preview = ScreenshotPreview()
        self.log_panel = LogPanel()
        self.workflow_monitor = WorkflowMonitor()
        self.reasoning_panel = ReasoningPanel()
        self.debug_console = DebugConsole()

        self.status_pill = QLabel("READY")
        self.status_pill.setObjectName("StatusPill")
        self.status_text = QLabel("Operator idle")
        self.status_text.setObjectName("MutedLabel")

        self._build_layout()
        self._build_status_bar()
        self._connect_signals()

        self.chat_panel.add_system_message("Operator console ready. Try: analyze screen")
        logger.info("ui.ready")

    def closeEvent(self, event) -> None:
        if self.runtime_state:
            self.runtime_state.mark_shutting_down()
        logging.getLogger().removeHandler(self.log_handler)
        if self.worker_thread and self.worker_thread.isRunning():
            self.worker_thread.quit()
            self.worker_thread.wait(1500)
        super().closeEvent(event)

    def _build_layout(self) -> None:
        root = QWidget()
        root_layout = QVBoxLayout()
        root_layout.setContentsMargins(12, 12, 12, 8)
        root_layout.setSpacing(10)

        root_layout.addWidget(self._build_header())

        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        main_splitter.setChildrenCollapsible(False)

        left_panel = self._build_left_panel()
        center_panel = self._build_center_panel()
        right_panel = self._build_right_panel()

        main_splitter.addWidget(left_panel)
        main_splitter.addWidget(center_panel)
        main_splitter.addWidget(right_panel)
        main_splitter.setStretchFactor(0, 2)
        main_splitter.setStretchFactor(1, 4)
        main_splitter.setStretchFactor(2, 3)
        main_splitter.setSizes([330, 560, 390])

        root_layout.addWidget(main_splitter, stretch=1)
        root.setLayout(root_layout)
        self.setCentralWidget(root)

    def _build_header(self) -> QWidget:
        header = QWidget()
        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)

        title_block = QWidget()
        title_layout = QVBoxLayout()
        title_layout.setContentsMargins(0, 0, 0, 0)
        title_layout.setSpacing(2)

        title = QLabel("AI Operator Console")
        title.setStyleSheet("font-size: 22px; font-weight: 750;")
        subtitle = QLabel("Autonomous macOS desktop agent workspace")
        subtitle.setObjectName("MutedLabel")

        title_layout.addWidget(title)
        title_layout.addWidget(subtitle)
        title_block.setLayout(title_layout)

        layout.addWidget(title_block, stretch=1)
        layout.addWidget(self.status_text)
        layout.addWidget(self.status_pill)
        header.setLayout(layout)
        return header

    def _build_left_panel(self) -> QWidget:
        container = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        layout.addWidget(Panel("Chat", self.chat_panel), stretch=1)
        layout.addWidget(Panel("Command Input", self.command_input))
        container.setLayout(layout)
        return container

    def _build_center_panel(self) -> QWidget:
        center_splitter = QSplitter(Qt.Orientation.Vertical)
        center_splitter.setChildrenCollapsible(False)
        center_splitter.addWidget(Panel("AI Response", self.response_panel))
        center_splitter.addWidget(Panel("Screenshot Preview", self.screenshot_preview))
        center_splitter.setStretchFactor(0, 3)
        center_splitter.setStretchFactor(1, 2)
        center_splitter.setSizes([430, 280])
        center_splitter.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        return center_splitter

    def _build_right_panel(self) -> QWidget:
        tabs = QTabWidget()
        tabs.addTab(Panel("AI Reasoning Trace", self.reasoning_panel), "Reasoning")
        tabs.addTab(Panel("Workflow Monitor", self.workflow_monitor), "Workflow")
        tabs.addTab(Panel("Action Log Console", self.log_panel), "Logs")
        tabs.addTab(Panel("Debug Console", self.debug_console), "Debug")
        tabs.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        return tabs

    def _build_status_bar(self) -> None:
        status_bar = QStatusBar()
        status_bar.showMessage("Ready")
        self.setStatusBar(status_bar)

    def _connect_signals(self) -> None:
        self.command_input.command_submitted.connect(self._run_command)
        self.log_emitter.message_emitted.connect(self.log_panel.append_log_record)

    def _run_command(self, raw_text: str) -> None:
        if self.worker_thread and self.worker_thread.isRunning():
            self.chat_panel.add_system_message("A command is already running.")
            return

        self.chat_panel.add_user_message(raw_text)
        self.response_panel.show_response("Running command...")
        self.reasoning_panel.clear()
        self.debug_console.show_data({"command": raw_text, "state": "running"})
        if self.runtime_state:
            self.runtime_state.mark_running()
        self._set_running(True)

        self.worker_thread = QThread(self)
        self.worker = CommandWorker(self.controller, raw_text)
        self.worker.moveToThread(self.worker_thread)

        self.worker_thread.started.connect(self.worker.run)
        self.worker.finished.connect(self._handle_result)
        self.worker.failed.connect(self._handle_worker_error)
        self.worker.finished.connect(self.worker_thread.quit)
        self.worker.failed.connect(self.worker_thread.quit)
        self.worker_thread.finished.connect(self.worker.deleteLater)
        self.worker_thread.finished.connect(self.worker_thread.deleteLater)
        self.worker_thread.finished.connect(self._clear_worker_refs)

        self.worker_thread.start()

    def _handle_result(self, result: AgentResult) -> None:
        status = "OK" if result.success else "ERROR"
        self.chat_panel.add_agent_message(result.message)
        self.response_panel.show_response(result.message)
        self.reasoning_panel.update_from_result_data(result.data)
        self.workflow_monitor.update_from_result_data(result.data)
        self.debug_console.show_data(
            {
                "command_id": result.command_id,
                "success": result.success,
                "created_at": result.created_at.isoformat(),
                "data": result.data,
            }
        )
        self.screenshot_preview.update_from_result_data(result.data)
        self.log_panel.append_message(f"{status}: {result.message}")
        if self.runtime_state:
            self.runtime_state.mark_idle()
        self._set_running(False, status=status)

    def _handle_worker_error(self, message: str) -> None:
        self.chat_panel.add_agent_message(f"Command failed: {message}")
        self.response_panel.show_response(f"Command failed: {message}")
        self.debug_console.show_data({"success": False, "error": message})
        self.log_panel.append_message(f"ERROR: {message}")
        if self.runtime_state:
            self.runtime_state.mark_idle()
        self._set_running(False, status="ERROR")

    def _clear_worker_refs(self) -> None:
        self.worker = None
        self.worker_thread = None

    def _set_running(self, running: bool, status: str | None = None) -> None:
        self.command_input.set_running(running)
        if running:
            self.status_pill.setText("RUNNING")
            self.status_pill.setStyleSheet(self._pill_style("#9a6700"))
            self.status_text.setText("Command in progress")
            self.statusBar().showMessage("Running command")
            return

        final_status = status or "READY"
        self.status_pill.setText(final_status)
        color = "#238636" if final_status in {"READY", "OK"} else "#da3633"
        self.status_pill.setStyleSheet(self._pill_style(color))
        self.status_text.setText("Operator idle")
        self.statusBar().showMessage("Ready")

    @staticmethod
    def _pill_style(background: str) -> str:
        return (
            f"background: {background};"
            "border-radius: 8px;"
            "color: #ffffff;"
            "font-size: 12px;"
            "font-weight: 600;"
            "padding: 4px 8px;"
        )
