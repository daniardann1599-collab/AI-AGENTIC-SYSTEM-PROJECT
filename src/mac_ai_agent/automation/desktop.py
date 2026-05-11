from datetime import datetime
import logging
from pathlib import Path
import time

try:
    import pyautogui
except Exception as exc:
    pyautogui = None
    PYAUTOGUI_IMPORT_ERROR = exc
else:
    PYAUTOGUI_IMPORT_ERROR = None

try:
    from pynput.keyboard import Controller as KeyboardController
    from pynput.mouse import Button, Controller as MouseController
except Exception as exc:
    KeyboardController = None
    MouseController = None
    Button = None
    PYNPUT_IMPORT_ERROR = exc
else:
    PYNPUT_IMPORT_ERROR = None

from mac_ai_agent.automation.applescript import AppleScriptRunner
from mac_ai_agent.automation.models import (
    AutomationResult,
    AutomationStatus,
    ScreenRegion,
    ScreenshotResult,
)
from mac_ai_agent.automation.safety import AutomationSafety
from mac_ai_agent.automation.verification import AutomationVerifier


logger = logging.getLogger(__name__)


class DesktopAutomation:
    def __init__(self, screenshot_dir: Path | None = None) -> None:
        if pyautogui is None:
            raise RuntimeError(f"PyAutoGUI is unavailable: {PYAUTOGUI_IMPORT_ERROR}")

        pyautogui.PAUSE = 0.15
        pyautogui.FAILSAFE = True

        width, height = pyautogui.size()
        self.safety = AutomationSafety(screen_width=width, screen_height=height)
        self.applescript = AppleScriptRunner(self.safety)
        self.verifier = AutomationVerifier(self.applescript)
        self.keyboard = KeyboardController() if KeyboardController else None
        self.mouse = MouseController() if MouseController else None
        self.screenshot_dir = screenshot_dir or Path("data/screenshots")
        self.screenshot_dir.mkdir(parents=True, exist_ok=True)

    def move_mouse(self, x: int, y: int, duration: float = 0.25) -> AutomationResult:
        safety_result = self.safety.validate_point(x, y)
        if not safety_result.success:
            return safety_result

        logger.info("automation.mouse.move", extra={"x": x, "y": y, "duration": duration})
        pyautogui.moveTo(x, y, duration=max(0.0, duration))
        return self.verifier.verify_mouse_position(x, y)

    def click(
        self,
        x: int | None = None,
        y: int | None = None,
        button: str = "left",
        clicks: int = 1,
    ) -> AutomationResult:
        if x is not None and y is not None:
            move_result = self.move_mouse(x, y)
            if not move_result.success:
                return move_result

        mouse_button = self._mouse_button(button)
        if self.mouse is None:
            return AutomationResult(
                AutomationStatus.FAILED,
                f"Mouse controller is unavailable: {PYNPUT_IMPORT_ERROR}",
                {"degraded": True},
            )
        logger.info(
            "automation.mouse.click",
            extra={"x": x, "y": y, "button": button, "clicks": clicks},
        )
        for _ in range(max(1, clicks)):
            self.mouse.click(mouse_button)
            time.sleep(0.05)

        position = pyautogui.position()
        return AutomationResult(
            AutomationStatus.SUCCEEDED,
            f"Clicked {button} button at ({position.x}, {position.y}).",
            {"x": position.x, "y": position.y, "button": button},
        )

    def scroll(self, amount: int) -> AutomationResult:
        safety_result = self.safety.validate_scroll(amount)
        if not safety_result.success:
            return safety_result

        logger.info("automation.mouse.scroll", extra={"amount": amount})
        pyautogui.scroll(amount)
        return AutomationResult(AutomationStatus.SUCCEEDED, f"Scrolled by {amount} clicks.")

    def type_text(self, text: str, interval: float = 0.01) -> AutomationResult:
        if self.keyboard is None:
            return AutomationResult(
                AutomationStatus.FAILED,
                f"Keyboard controller is unavailable: {PYNPUT_IMPORT_ERROR}",
                {"degraded": True},
            )

        safety_result = self.safety.validate_text(text)
        if not safety_result.success:
            return safety_result

        logger.info("automation.keyboard.type", extra={"length": len(text)})
        self.keyboard.type(text)
        if interval > 0:
            time.sleep(min(interval * len(text), 2.0))
        return AutomationResult(
            AutomationStatus.SUCCEEDED,
            f"Typed {len(text)} characters.",
            {"length": len(text)},
        )

    def press_key(self, key: str) -> AutomationResult:
        normalized = self._normalize_key(key)
        logger.info("automation.keyboard.press", extra={"key": normalized})
        pyautogui.press(normalized)
        return AutomationResult(AutomationStatus.SUCCEEDED, f"Pressed {normalized}.")

    def hotkey(self, *keys: str) -> AutomationResult:
        normalized_keys = tuple(self._normalize_key(key) for key in keys if key)
        if not normalized_keys:
            return AutomationResult(AutomationStatus.FAILED, "No hotkey keys were provided.")

        logger.info("automation.keyboard.hotkey", extra={"keys": normalized_keys})
        pyautogui.hotkey(*normalized_keys)
        return AutomationResult(
            AutomationStatus.SUCCEEDED,
            f"Pressed hotkey {'+'.join(normalized_keys)}.",
            {"keys": normalized_keys},
        )

    def open_application(self, app_name: str) -> AutomationResult:
        logger.info("automation.app.open", extra={"app": app_name})
        result = self.applescript.activate_application(app_name)
        if not result.success:
            return result

        verification = self.verifier.verify_active_application(app_name)
        if verification.success:
            return verification
        return AutomationResult(
            AutomationStatus.SUCCEEDED,
            f"Opened {app_name}. Verification note: {verification.message}",
            verification.data,
        )

    def create_file(self, file_path: str, content: str) -> AutomationResult:
        logger.info("automation.file.create", extra={"path": file_path})
        try:
            path = Path(file_path).expanduser().resolve()
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
            return AutomationResult(
                AutomationStatus.SUCCEEDED,
                f"Successfully created file at {path}",
                {"path": str(path)}
            )
        except Exception as e:
            logger.error("automation.file.create.error", extra={"error": str(e)})
            return AutomationResult(
                AutomationStatus.FAILED,
                f"Failed to create file: {str(e)}"
            )

    def switch_to_application(self, app_name: str) -> AutomationResult:
        logger.info("automation.app.switch", extra={"app": app_name})
        return self.open_application(app_name)

    def switch_window(self) -> AutomationResult:
        logger.info("automation.window.switch_next")
        return self.hotkey("command", "`")

    def screenshot(self, output_path: Path | None = None) -> Path:
        result = self.capture_screenshot(output_path)
        if not result.success:
            raise RuntimeError(result.message)
        return Path(result.data["path"])

    def capture_screenshot(
        self,
        output_path: Path | None = None,
        region: ScreenRegion | None = None,
    ) -> AutomationResult:
        output_path = output_path or self._new_screenshot_path(region)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        if region is not None:
            safety_result = self.safety.validate_region(region)
            if not safety_result.success:
                return safety_result
            logger.info(
                "automation.screenshot.region",
                extra={
                    "path": str(output_path),
                    "x": region.x,
                    "y": region.y,
                    "width": region.width,
                    "height": region.height,
                },
            )
            image = pyautogui.screenshot(
                region=(region.x, region.y, region.width, region.height)
            )
        else:
            logger.info("automation.screenshot.full", extra={"path": str(output_path)})
            image = pyautogui.screenshot()

        image.save(output_path)
        verification = self.verifier.verify_file_exists(output_path)
        if not verification.success:
            return verification

        screenshot_result = ScreenshotResult(path=output_path, region=region)
        return AutomationResult(
            AutomationStatus.SUCCEEDED,
            f"Screenshot saved to {output_path}.",
            {"path": str(screenshot_result.path), "region": region.__dict__ if region else None},
        )

    def select_region_from_points(
        self,
        start_x: int,
        start_y: int,
        end_x: int,
        end_y: int,
    ) -> AutomationResult:
        first_point = self.safety.validate_point(start_x, start_y)
        if not first_point.success:
            return first_point
        second_point = self.safety.validate_point(end_x, end_y)
        if not second_point.success:
            return second_point

        region = ScreenRegion(
            x=min(start_x, end_x),
            y=min(start_y, end_y),
            width=abs(end_x - start_x),
            height=abs(end_y - start_y),
        )
        region_result = self.safety.validate_region(region)
        if not region_result.success:
            return region_result

        logger.info("automation.region.select", extra=region.__dict__)
        return AutomationResult(
            AutomationStatus.SUCCEEDED,
            f"Selected region x={region.x}, y={region.y}, width={region.width}, height={region.height}.",
            {"region": region.__dict__},
        )

    def search_google(self, query: str, browser_app: str = "Safari") -> AutomationResult:
        open_result = self.open_application(browser_app)
        if not open_result.success:
            return open_result

        query = query.strip()
        url = "https://www.google.com"
        if query:
            url = f"https://www.google.com/search?q={query.replace(' ', '+')}"

        self.hotkey("command", "l")
        type_result = self.type_text(url)
        if not type_result.success:
            return type_result
        self.press_key("enter")
        message = f"Searched Google for: {query}" if query else "Opened Google."
        return AutomationResult(
            AutomationStatus.SUCCEEDED,
            message,
            {"query": query, "browser": browser_app},
        )

    @staticmethod
    def _mouse_button(button: str):
        if Button is None:
            return None
        normalized = button.lower().strip()
        if normalized == "right":
            return Button.right
        if normalized == "middle":
            return Button.middle
        return Button.left

    @staticmethod
    def _normalize_key(key: str) -> str:
        aliases = {
            "cmd": "command",
            "command": "command",
            "return": "enter",
            "esc": "escape",
            "option": "alt",
        }
        normalized = key.lower().strip()
        return aliases.get(normalized, normalized)

    def _new_screenshot_path(self, region: ScreenRegion | None) -> Path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        suffix = "region" if region else "full"
        return self.screenshot_dir / f"screenshot_{suffix}_{timestamp}.png"
