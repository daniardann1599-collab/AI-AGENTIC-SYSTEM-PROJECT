import logging
from pathlib import Path

from mac_ai_agent.automation.command_parser import AutomationCommandParser
from mac_ai_agent.automation.models import (
    AutomationAction,
    AutomationResult,
    AutomationStatus,
    ScreenRegion,
)
from mac_ai_agent.core.security import SecurityDecisionType, SecurityManager


logger = logging.getLogger(__name__)


class AutomationEngine:
    def __init__(self, screenshot_dir: Path | None = None) -> None:
        self.parser = AutomationCommandParser()
        self.security = SecurityManager()
        self.desktop = None
        self.startup_error: str | None = None
        try:
            from mac_ai_agent.automation.desktop import DesktopAutomation

            self.desktop = DesktopAutomation(screenshot_dir=screenshot_dir)
        except Exception as exc:
            self.startup_error = str(exc)
            logger.warning("automation.engine.degraded", extra={"error": self.startup_error})

    def run_desktop_command(self, instruction: str) -> AutomationResult:
        logger.info("automation.engine.request", extra={"instruction": instruction})
        actions = self.parser.parse_many(instruction)
        return self.run_workflow(actions)

    def run_workflow(self, actions: list[AutomationAction]) -> AutomationResult:
        if not actions:
            return AutomationResult(AutomationStatus.FAILED, "No automation actions were provided.")

        messages: list[str] = []
        action_data: list[dict[str, object]] = []

        for index, action in enumerate(actions, start=1):
            security_decision = self.security.validate_automation_action(action.name, action.args)
            if security_decision.blocked:
                logger.warning(
                    "automation.workflow.step.blocked",
                    extra={"action": action.name, "reason": security_decision.reason},
                )
                result = AutomationResult(
                    AutomationStatus.BLOCKED,
                    f"Blocked by safety policy: {security_decision.reason}",
                    {"matched_rules": security_decision.matched_rules},
                )
                messages.append(f"{index}. [{result.status.value}] {result.message}")
                action_data.append({"action": action.name, "data": result.data})
                return AutomationResult(result.status, "\n".join(messages), {"actions": action_data})

            if security_decision.decision == SecurityDecisionType.CONFIRM:
                logger.info(
                    "automation.workflow.step.confirmed_at_controller_boundary",
                    extra={"action": action.name, "reason": security_decision.reason},
                )

            logger.info(
                "automation.workflow.step.start",
                extra={"index": index, "action": action.name, "description": action.description},
            )
            result = self.run_action(action)
            messages.append(f"{index}. [{result.status.value}] {result.message}")
            action_data.append({"action": action.name, "data": result.data})

            logger.info(
                "automation.workflow.step.finish",
                extra={"index": index, "action": action.name, "status": result.status.value},
            )

            if not result.success:
                return AutomationResult(
                    result.status,
                    "\n".join(messages),
                    {"actions": action_data},
                )

        return AutomationResult(
            AutomationStatus.SUCCEEDED,
            "\n".join(messages),
            {"actions": action_data},
        )

    def run_action(self, action: AutomationAction) -> AutomationResult:
        if self.desktop is None:
            return AutomationResult(
                AutomationStatus.FAILED,
                f"Desktop automation is unavailable: {self.startup_error}",
                {"degraded": True},
            )

        match action.name:
            case "noop":
                return AutomationResult(AutomationStatus.FAILED, "No automation instruction was provided.")
            case "open_application":
                return self.desktop.open_application(str(action.args[0]))
            case "create_file":
                return self.desktop.create_file(str(action.args[0]), str(action.args[1]))
            case "switch_application":
                return self.desktop.switch_to_application(str(action.args[0]))
            case "switch_window":
                return self.desktop.switch_window()
            case "move_mouse":
                return self.desktop.move_mouse(int(action.args[0]), int(action.args[1]))
            case "click":
                return self.desktop.click(int(action.args[0]), int(action.args[1]), str(action.args[2]))
            case "click_current":
                return self.desktop.click(button=str(action.args[0]))
            case "scroll":
                return self.desktop.scroll(int(action.args[0]))
            case "type_text":
                return self.desktop.type_text(str(action.args[0]))
            case "press_key":
                return self.desktop.press_key(str(action.args[0]))
            case "hotkey":
                return self.desktop.hotkey(*(str(key) for key in action.args))
            case "screenshot":
                return self.desktop.capture_screenshot()
            case "screenshot_region":
                region = action.args[0]
                if not isinstance(region, ScreenRegion):
                    return AutomationResult(AutomationStatus.FAILED, "Invalid screenshot region.")
                return self.desktop.capture_screenshot(region=region)
            case "select_region":
                return self.desktop.select_region_from_points(
                    int(action.args[0]),
                    int(action.args[1]),
                    int(action.args[2]),
                    int(action.args[3]),
                )
            case "search_google":
                return self.desktop.search_google(str(action.args[0]))
            case _:
                instruction = str(action.args[0]) if action.args else action.description
                return AutomationResult(
                    AutomationStatus.FAILED,
                    (
                        f"Unsupported automation instruction: {instruction}. "
                        "Try examples like 'open Safari', 'switch to Chrome', "
                        "'type hello', 'click 400 300', or 'search Google for Python'."
                    ),
                )
