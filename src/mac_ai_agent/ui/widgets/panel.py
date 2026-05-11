from PyQt6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget


class Panel(QFrame):
    def __init__(self, title: str, content: QWidget) -> None:
        super().__init__()
        self.setObjectName("Panel")

        title_label = QLabel(title)
        title_label.setObjectName("PanelTitle")

        layout = QVBoxLayout()
        layout.setContentsMargins(12, 10, 12, 12)
        layout.setSpacing(8)
        layout.addWidget(title_label)
        layout.addWidget(content)
        self.setLayout(layout)
