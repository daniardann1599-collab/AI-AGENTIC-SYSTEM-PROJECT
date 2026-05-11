from datetime import datetime

from PyQt6.QtWidgets import QPlainTextEdit


class LogPanel(QPlainTextEdit):
    def __init__(self) -> None:
        super().__init__()
        self.setReadOnly(True)

    def append_message(self, message: str) -> None:
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.appendPlainText(f"[{timestamp}] {message}")

    def append_log_record(self, level: str, message: str) -> None:
        self.appendPlainText(f"{level:<8} {message}")
