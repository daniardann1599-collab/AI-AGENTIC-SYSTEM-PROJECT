import sys
from PyQt6.QtWidgets import QWidget, QLabel, QPushButton, QVBoxLayout, QApplication
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import Qt, QTimer

from ..utils.shared_state import SharedState
from ..screenshot.manager import ScreenshotManager

class MainWindow(QWidget):
    """Simple main window.

    Shows the latest screenshot and provides a button to start/stop the autonomous agent.
    """

    def __init__(self, state: SharedState):
        super().__init__()
        self.state = state
        self.setWindowTitle("AI Desktop Agent")
        self.setMinimumSize(800, 600)
        self._setup_ui()
        self._connect_signals()
        # Initialize screenshot manager (runs in its own thread)
        self.screenshot_manager = ScreenshotManager(state)
        self.screenshot_manager.start()
        # Periodically refresh the displayed image
        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(self.update_screenshot)
        self.refresh_timer.start(2000)  # update every 2 seconds

    def _setup_ui(self) -> None:
        self.layout = QVBoxLayout(self)
        self.image_label = QLabel("No screenshot yet", self)
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.layout.addWidget(self.image_label)
        self.toggle_btn = QPushButton("Start Agent", self)
        self.layout.addWidget(self.toggle_btn)

    def _connect_signals(self) -> None:
        self.toggle_btn.clicked.connect(self.toggle_agent)

    def toggle_agent(self) -> None:
        running = self.state.get("agent_running", False)
        if running:
            self.state.set("agent_running", False)
            self.toggle_btn.setText("Start Agent")
        else:
            self.state.set("agent_running", True)
            self.toggle_btn.setText("Stop Agent")
        # Log the user action
        logger = self.state.get("logger")
        if logger:
            logger.info(f"User toggled agent to {'running' if not running else 'stopped'}")

    def update_screenshot(self) -> None:
        """Fetch latest screenshot bytes from shared state and display them."""
        img_path = self.state.get("latest_screenshot")
        if img_path:
            pixmap = QPixmap(str(img_path))
            if not pixmap.isNull():
                self.image_label.setPixmap(pixmap.scaled(self.image_label.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
                return
        # fallback if no image
        self.image_label.setText("No screenshot yet")

    def closeEvent(self, event):
        # Clean up background threads when window closes
        self.screenshot_manager.stop()
        super().closeEvent(event)
