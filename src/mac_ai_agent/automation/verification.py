from pathlib import Path

try:
    import pyautogui
except Exception:
    pyautogui = None

from mac_ai_agent.automation.applescript import AppleScriptRunner
from mac_ai_agent.automation.models import AutomationResult, AutomationStatus


class AutomationVerifier:
    def __init__(self, applescript: AppleScriptRunner) -> None:
        self.applescript = applescript

    def verify_mouse_position(self, expected_x: int, expected_y: int, tolerance: int = 4) -> AutomationResult:
        if pyautogui is None:
            return AutomationResult(
                AutomationStatus.FAILED,
                "Mouse position verification is unavailable because PyAutoGUI could not load.",
                {"degraded": True},
            )
        actual_x, actual_y = pyautogui.position()
        if abs(actual_x - expected_x) <= tolerance and abs(actual_y - expected_y) <= tolerance:
            return AutomationResult(
                AutomationStatus.SUCCEEDED,
                f"Mouse is at ({actual_x}, {actual_y}).",
                {"x": actual_x, "y": actual_y},
            )
        return AutomationResult(
            AutomationStatus.FAILED,
            f"Mouse ended at ({actual_x}, {actual_y}), expected ({expected_x}, {expected_y}).",
            {"x": actual_x, "y": actual_y},
        )

    def verify_file_exists(self, path: Path) -> AutomationResult:
        if path.exists() and path.stat().st_size > 0:
            return AutomationResult(
                AutomationStatus.SUCCEEDED,
                f"File created at {path}.",
                {"path": str(path)},
            )
        return AutomationResult(AutomationStatus.FAILED, f"Expected file was not created: {path}")

    def verify_active_application(self, app_name: str) -> AutomationResult:
        active_name = self.applescript.active_application_name()
        if active_name.lower() == app_name.lower():
            return AutomationResult(
                AutomationStatus.SUCCEEDED,
                f"{app_name} is active.",
                {"active_application": active_name},
            )
        return AutomationResult(
            AutomationStatus.FAILED,
            f"Active application is {active_name}, expected {app_name}.",
            {"active_application": active_name},
        )
