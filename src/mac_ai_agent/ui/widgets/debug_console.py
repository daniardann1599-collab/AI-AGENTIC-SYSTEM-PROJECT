import json
from typing import Any

from PyQt6.QtWidgets import QPlainTextEdit


class DebugConsole(QPlainTextEdit):
    def __init__(self) -> None:
        super().__init__()
        self.setReadOnly(True)
        self.setPlaceholderText("Structured result data and debug details will appear here.")

    def show_data(self, data: dict[str, Any]) -> None:
        self.setPlainText(json.dumps(data, indent=2, default=str))
