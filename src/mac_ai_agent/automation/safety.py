import logging
import re

from mac_ai_agent.automation.models import AutomationResult, AutomationStatus, ScreenRegion


logger = logging.getLogger(__name__)


class AutomationSafety:
    def __init__(
        self,
        screen_width: int,
        screen_height: int,
        max_scroll_clicks: int = 20,
        max_typing_chars: int = 2_000,
    ) -> None:
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.max_scroll_clicks = max_scroll_clicks
        self.max_typing_chars = max_typing_chars

    def validate_point(self, x: int, y: int) -> AutomationResult:
        if 0 <= x < self.screen_width and 0 <= y < self.screen_height:
            return AutomationResult(AutomationStatus.SUCCEEDED, "Point is inside screen bounds.")
        logger.warning("automation.safety.block_point", extra={"x": x, "y": y})
        return AutomationResult(
            AutomationStatus.BLOCKED,
            f"Point ({x}, {y}) is outside screen bounds {self.screen_width}x{self.screen_height}.",
        )

    def validate_region(self, region: ScreenRegion) -> AutomationResult:
        if region.width <= 0 or region.height <= 0:
            return AutomationResult(AutomationStatus.BLOCKED, "Region width and height must be positive.")
        if region.x < 0 or region.y < 0:
            return AutomationResult(AutomationStatus.BLOCKED, "Region cannot start outside the screen.")
        if region.x + region.width > self.screen_width:
            return AutomationResult(AutomationStatus.BLOCKED, "Region extends beyond the right screen edge.")
        if region.y + region.height > self.screen_height:
            return AutomationResult(AutomationStatus.BLOCKED, "Region extends beyond the bottom screen edge.")
        return AutomationResult(AutomationStatus.SUCCEEDED, "Region is inside screen bounds.")

    def validate_scroll(self, amount: int) -> AutomationResult:
        if abs(amount) <= self.max_scroll_clicks:
            return AutomationResult(AutomationStatus.SUCCEEDED, "Scroll amount is safe.")
        logger.warning("automation.safety.block_scroll", extra={"amount": amount})
        return AutomationResult(
            AutomationStatus.BLOCKED,
            f"Scroll amount {amount} is too large. Limit is +/-{self.max_scroll_clicks}.",
        )

    def validate_text(self, text: str) -> AutomationResult:
        if len(text) <= self.max_typing_chars:
            return AutomationResult(AutomationStatus.SUCCEEDED, "Text length is safe.")
        logger.warning("automation.safety.block_text", extra={"length": len(text)})
        return AutomationResult(
            AutomationStatus.BLOCKED,
            f"Text is too long to type safely. Limit is {self.max_typing_chars} characters.",
        )

    def validate_application_name(self, app_name: str) -> AutomationResult:
        if re.fullmatch(r"[A-Za-z0-9 ._+-]{1,80}", app_name):
            return AutomationResult(AutomationStatus.SUCCEEDED, "Application name is safe.")
        logger.warning("automation.safety.block_app_name", extra={"app_name": app_name})
        return AutomationResult(
            AutomationStatus.BLOCKED,
            "Application name contains unsupported characters.",
        )
