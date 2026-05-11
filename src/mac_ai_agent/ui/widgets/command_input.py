from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QLineEdit, QPushButton, QWidget


class CommandInput(QWidget):
    command_submitted = pyqtSignal(str)

    def __init__(self) -> None:
        super().__init__()
        self.input = QLineEdit()
        self.input.setPlaceholderText("Ask the operator, for example: analyze screen")
        self.input.returnPressed.connect(self._submit)

        self.run_button = QPushButton("Run")
        self.run_button.clicked.connect(self._submit)

        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        layout.addWidget(self.input, stretch=1)
        layout.addWidget(self.run_button)
        self.setLayout(layout)

    def set_running(self, running: bool) -> None:
        self.input.setDisabled(running)
        self.run_button.setDisabled(running)
        self.run_button.setText("Running" if running else "Run")

    def _submit(self) -> None:
        command = self.input.text().strip()
        if not command:
            return
        self.input.clear()
        self.command_submitted.emit(command)
