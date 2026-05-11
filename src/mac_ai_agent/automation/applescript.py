import logging

from mac_ai_agent.automation.models import AutomationResult, AutomationStatus
from mac_ai_agent.automation.safety import AutomationSafety
from mac_ai_agent.core.security import SecurityManager


logger = logging.getLogger(__name__)


class AppleScriptRunner:
    def __init__(self, safety: AutomationSafety) -> None:
        self.safety = safety
        self.security = SecurityManager()

    def run(self, script: str) -> AutomationResult:
        security_decision = self.security.validate_applescript(script)
        if security_decision.blocked:
            return AutomationResult(
                AutomationStatus.BLOCKED,
                f"Blocked AppleScript by safety policy: {security_decision.reason}",
                {"matched_rules": security_decision.matched_rules},
            )

        logger.info("automation.applescript.run", extra={"script": script})
        completed = self.security.safe_subprocess_run(
            ["osascript", "-e", script],
            timeout=10,
        )
        if completed.returncode != 0:
            return AutomationResult(
                AutomationStatus.FAILED,
                completed.stderr.strip() or "AppleScript command failed.",
            )
        return AutomationResult(
            AutomationStatus.SUCCEEDED,
            completed.stdout.strip() or "AppleScript command completed.",
        )

    def activate_application(self, app_name: str) -> AutomationResult:
        safety_result = self.safety.validate_application_name(app_name)
        if not safety_result.success:
            return safety_result
        escaped_name = self._escape_string(app_name)
        return self.run(f'tell application "{escaped_name}" to activate')

    def active_application_name(self) -> str:
        result = self.run(
            'tell application "System Events" to get name of first application process whose frontmost is true'
        )
        return result.message.strip() if result.success else "Unknown"

    def visible_window_count(self, app_name: str) -> int:
        safety_result = self.safety.validate_application_name(app_name)
        if not safety_result.success:
            return 0
        escaped_name = self._escape_string(app_name)
        script = (
            'tell application "System Events" to tell process '
            f'"{escaped_name}" to count windows'
        )
        result = self.run(script)
        if not result.success:
            return 0
        try:
            return int(result.message)
        except ValueError:
            return 0

    @staticmethod
    def _escape_string(value: str) -> str:
        return value.replace("\\", "\\\\").replace('"', '\\"')
