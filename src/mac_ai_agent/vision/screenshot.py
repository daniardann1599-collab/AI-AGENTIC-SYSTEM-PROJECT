from datetime import datetime
import logging
from pathlib import Path

try:
    import pyautogui
except Exception as exc:
    pyautogui = None
    PYAUTOGUI_IMPORT_ERROR = exc
else:
    PYAUTOGUI_IMPORT_ERROR = None

from mac_ai_agent.automation.applescript import AppleScriptRunner
from mac_ai_agent.automation.safety import AutomationSafety
from mac_ai_agent.vision.models import ImageRegion, ScreenshotCapture


logger = logging.getLogger(__name__)


class ScreenshotManager:
    def __init__(self, screenshot_dir: Path) -> None:
        self.startup_error: str | None = None
        self.screenshot_dir = screenshot_dir
        self.full_screen_dir = screenshot_dir / "full"
        self.active_window_dir = screenshot_dir / "active_window"
        self.region_dir = screenshot_dir / "regions"
        self.full_screen_dir.mkdir(parents=True, exist_ok=True)
        self.active_window_dir.mkdir(parents=True, exist_ok=True)
        self.region_dir.mkdir(parents=True, exist_ok=True)

        if pyautogui is None:
            self.startup_error = f"Screenshot capture unavailable: {PYAUTOGUI_IMPORT_ERROR}"
            logger.warning("vision.screenshot.degraded", extra={"error": self.startup_error})
            screen_width, screen_height = 1440, 900
        else:
            try:
                screen_width, screen_height = pyautogui.size()
            except Exception as exc:
                self.startup_error = f"Screenshot screen-size check failed: {exc}"
                logger.warning("vision.screenshot.size_failed", extra={"error": self.startup_error})
                screen_width, screen_height = 1440, 900
        self.safety = AutomationSafety(screen_width=screen_width, screen_height=screen_height)
        self.applescript = AppleScriptRunner(self.safety)

    def capture_full_screen(self) -> ScreenshotCapture:
        self._ensure_pyautogui()
        output_path = self.full_screen_dir / self._filename("full")
        logger.info("vision.screenshot.full", extra={"path": str(output_path)})
        image = pyautogui.screenshot()
        image.save(output_path)
        return ScreenshotCapture(path=output_path, source="full_screen")

    def capture_active_window(self) -> ScreenshotCapture:
        region = self.get_active_window_region()
        if region is None:
            logger.warning("vision.screenshot.active_window.fallback_full")
            return self.capture_full_screen()
        return self.capture_region(region, source="active_window")

    def capture_region(self, region: ImageRegion, source: str = "region") -> ScreenshotCapture:
        self._ensure_pyautogui()
        safety_result = self.safety.validate_region(
            self._to_safety_region(region)
        )
        if not safety_result.success:
            raise ValueError(safety_result.message)

        directory = self.active_window_dir if source == "active_window" else self.region_dir
        output_path = directory / self._filename(source)
        logger.info(
            "vision.screenshot.region",
            extra={
                "path": str(output_path),
                "source": source,
                "x": region.x,
                "y": region.y,
                "width": region.width,
                "height": region.height,
            },
        )
        image = pyautogui.screenshot(region=(region.x, region.y, region.width, region.height))
        image.save(output_path)
        return ScreenshotCapture(path=output_path, source=source, region=region)

    def get_active_window_region(self) -> ImageRegion | None:
        script = """
        tell application "System Events"
            set frontApp to first application process whose frontmost is true
            if (count of windows of frontApp) is 0 then return ""
            set windowPosition to position of window 1 of frontApp
            set windowSize to size of window 1 of frontApp
            return (item 1 of windowPosition as text) & "," & (item 2 of windowPosition as text) & "," & (item 1 of windowSize as text) & "," & (item 2 of windowSize as text)
        end tell
        """
        result = self.applescript.run(script)
        if not result.success or not result.message:
            logger.warning("vision.active_window.bounds_failed", extra={"message": result.message})
            return None

        try:
            x, y, width, height = [int(float(part.strip())) for part in result.message.split(",")]
        except ValueError:
            logger.warning("vision.active_window.bounds_parse_failed", extra={"message": result.message})
            return None

        x = max(0, x)
        y = max(0, y)
        width = min(width, self.safety.screen_width - x)
        height = min(height, self.safety.screen_height - y)
        if width <= 0 or height <= 0:
            return None
        return ImageRegion(x=x, y=y, width=width, height=height)

    def capture(self) -> Path:
        return self.capture_full_screen().path

    @staticmethod
    def _ensure_pyautogui() -> None:
        if pyautogui is None:
            raise RuntimeError(f"Screenshot capture is unavailable: {PYAUTOGUI_IMPORT_ERROR}")

    @staticmethod
    def _filename(prefix: str) -> str:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"{prefix}_{timestamp}.png"

    @staticmethod
    def _to_safety_region(region: ImageRegion):
        from mac_ai_agent.automation.models import ScreenRegion

        return ScreenRegion(region.x, region.y, region.width, region.height)


ScreenshotService = ScreenshotManager
