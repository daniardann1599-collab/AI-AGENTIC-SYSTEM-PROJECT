from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from PyQt6.QtCore import QObject, pyqtSignal, pyqtSlot

if TYPE_CHECKING:
    from mac_ai_agent.agent.controller import AgentController


logger = logging.getLogger(__name__)


class CommandWorker(QObject):
    finished = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, controller: AgentController, command: str) -> None:
        super().__init__()
        self.controller = controller
        self.command = command

    @pyqtSlot()
    def run(self) -> None:
        try:
            logger.info("ui.worker.command.start", extra={"command": self.command})
            result = self.controller.handle_user_command(self.command)
            self.finished.emit(result)
        except Exception as exc:
            logger.exception("ui.worker.command.failed")
            self.failed.emit(str(exc))
