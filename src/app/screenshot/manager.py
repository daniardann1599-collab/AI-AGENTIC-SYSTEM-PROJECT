import threading
import time
from pathlib import Path
from typing import Optional

import pyautogui

from ..utils.shared_state import SharedState
from ..config import Config

class ScreenshotManager(threading.Thread):
    """Background thread that periodically takes screenshots.

    The screenshot image path is stored in the shared state under the key
    ``latest_screenshot`` so the UI can display it.
    """

    def __init__(self, state: SharedState, interval: float = 2.0):
        super().__init__(daemon=True)
        self.state = state
        self.interval = interval
        self._stop_event = threading.Event()
        self.config = Config()
        self.screenshot_dir = self.config.SCREENSHOT_DIR
        self.screenshot_dir.mkdir(parents=True, exist_ok=True)
        self.counter = 0

    def run(self) -> None:
        logger = self.state.get("logger")
        logger.info("Screenshot manager started")
        while not self._stop_event.is_set():
            img_path = self._capture()
            self.state.set("latest_screenshot", img_path)
            time.sleep(self.interval)
        logger.info("Screenshot manager stopped")

    def _capture(self) -> Path:
        """Capture the whole screen and return the saved image path."""
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        filename = f"screenshot_{timestamp}_{self.counter}.png"
        self.counter += 1
        path = self.screenshot_dir / filename
        img = pyautogui.screenshot()
        img.save(path)
        return path

    def stop(self) -> None:
        self._stop_event.set()
