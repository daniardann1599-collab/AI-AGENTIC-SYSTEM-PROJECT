from datetime import datetime

from PyQt6.QtWidgets import QListWidget, QListWidgetItem


class ChatPanel(QListWidget):
    def add_user_message(self, text: str) -> None:
        self._add_message("USER", text)

    def add_agent_message(self, text: str) -> None:
        self._add_message("AGENT", text)

    def add_system_message(self, text: str) -> None:
        self._add_message("SYSTEM", text)

    def _add_message(self, author: str, text: str) -> None:
        timestamp = datetime.now().strftime("%H:%M:%S")
        item = QListWidgetItem(f"[{timestamp}] {author}\n{text}")
        self.addItem(item)
        self.scrollToBottom()
