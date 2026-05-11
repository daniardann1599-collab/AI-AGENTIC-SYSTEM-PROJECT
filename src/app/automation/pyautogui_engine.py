import time
import logging
from typing import Any, Dict
import pyautogui


class PyAutoGUIEngine:
    """Simple wrapper around PyAutoGUI for UI automation.

    The methods map directly to PyAutoGUI functions and log actions for
    debugging. All coordinates are assumed to be screen coordinates.
    """

    def __init__(self) -> None:
        self.logger = logging.getLogger("ai_agent.automation.pyautogui")
        # A short pause after each action to let the system catch up.
        pyautogui.PAUSE = 0.5

    def click(self, x: int, y: int, clicks: int = 1, interval: float = 0.25) -> None:
        """Move to (x, y) and click.

        Parameters:
            x, y: Screen coordinates.
            clicks: Number of clicks.
            interval: Time between clicks.
        """
        self.logger.info(f"Clicking at ({x}, {y}) with {clicks} clicks")
        pyautogui.click(x=x, y=y, clicks=clicks, interval=interval)
        time.sleep(0.1)

    def type_text(self, text: str, interval: float = 0.05) -> None:
        """Type the given text using the keyboard.
        """
        self.logger.info(f"Typing text: {text!r}")
        pyautogui.write(text, interval=interval)
        time.sleep(0.1)

    def press(self, key: str) -> None:
        """Press a single key (e.g., "enter", "esc")."""
        self.logger.info(f"Pressing key: {key}")
        pyautogui.press(key)
        time.sleep(0.1)

    def hotkey(self, *keys: str) -> None:
        """Press a combination of keys together (e.g., ctrl, c)."""
        self.logger.info(f"Hotkey combination: {keys}")
        pyautogui.hotkey(*keys)
        time.sleep(0.1)
