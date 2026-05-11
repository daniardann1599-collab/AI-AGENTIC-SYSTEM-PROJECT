from PyQt6.QtWidgets import QPlainTextEdit


class ResponsePanel(QPlainTextEdit):
    def __init__(self) -> None:
        super().__init__()
        self.setReadOnly(True)
        self.setPlaceholderText("AI response output will appear here.")

    def show_response(self, text: str) -> None:
        self.setPlainText(text)
