from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
import logging
import re
import subprocess
from uuid import uuid4


logger = logging.getLogger(__name__)


class SecurityDecisionType(StrEnum):
    ALLOW = "allow"
    CONFIRM = "confirm"
    BLOCK = "block"


@dataclass(frozen=True)
class SecurityDecision:
    decision: SecurityDecisionType
    reason: str
    confirmation_id: str | None = None
    matched_rules: list[str] = field(default_factory=list)

    @property
    def allowed(self) -> bool:
        return self.decision == SecurityDecisionType.ALLOW

    @property
    def requires_confirmation(self) -> bool:
        return self.decision == SecurityDecisionType.CONFIRM

    @property
    def blocked(self) -> bool:
        return self.decision == SecurityDecisionType.BLOCK


class SecurityManager:
    def __init__(self, application_whitelist: set[str] | None = None) -> None:
        self.application_whitelist = {
            self._normalize_app_name(app)
            for app in (
                application_whitelist
                or {
                    "Safari",
                    "Google Chrome",
                    "Chrome",
                    "Firefox",
                    "Finder",
                    "Preview",
                    "TextEdit",
                    "Notes",
                    "Calculator",
                    "Calendar",
                    "System Settings",
                    "MetaTrader 5",
                    "MetaTrader",
                }
            )
        }
        self.forbidden_patterns = [
            r"\brm\s+-rf\b",
            r"\bsudo\b",
            r"\bchmod\s+-R\b",
            r"\bchown\s+-R\b",
            r"\bmkfs\b",
            r"\bdiskutil\s+erase",
            r"\bdiskutil\s+partition",
            r"\bshutdown\b",
            r"\breboot\b",
            r"\bkillall\b",
            r"\bpkill\b",
            r"\bcurl\b.*\|\s*(?:sh|bash|zsh)",
            r"\bwget\b.*\|\s*(?:sh|bash|zsh)",
            r">\s*/dev/",
            r"\blaunchctl\b",
            r"\bdefaults\s+delete\b",
        ]
        self.confirmation_patterns = [
            r"\bclick\b",
            r"\bright click\b",
            r"\bhotkey\b",
            r"\bpress\b",
            r"\btype\b",
            r"\bwrite\b",
            r"\bscroll\b",
            r"\bswitch\s+window",
        ]

    def validate_user_command(self, raw_text: str) -> SecurityDecision:
        lowered = raw_text.lower().strip()
        forbidden = self._matched_patterns(lowered, self.forbidden_patterns)
        if forbidden:
            return self._block("Command matched forbidden safety rules.", forbidden)

        open_app = self.extract_requested_application(raw_text)
        if open_app and not self.is_application_allowed(open_app):
            return self._block(
                f"Application '{open_app}' is not in the automation whitelist.",
                [f"application:{open_app}"],
            )

        confirm_matches = self._matched_patterns(lowered, self.confirmation_patterns)
        if confirm_matches:
            return self._confirm("This command controls the desktop and needs confirmation.", confirm_matches)

        return SecurityDecision(SecurityDecisionType.ALLOW, "Command passed safety checks.")

    def validate_automation_action(self, action_name: str, args: tuple) -> SecurityDecision:
        if action_name in {"click", "click_current", "hotkey", "type_text", "press_key", "scroll"}:
            return self._confirm(f"Automation action '{action_name}' requires confirmation.", [action_name])

        if action_name in {"open_application", "switch_application"} and args:
            app_name = str(args[0])
            if not self.is_application_allowed(app_name):
                return self._block(
                    f"Application '{app_name}' is not in the automation whitelist.",
                    [f"application:{app_name}"],
                )

        return SecurityDecision(SecurityDecisionType.ALLOW, "Automation action passed safety checks.")

    def validate_applescript(self, script: str) -> SecurityDecision:
        lowered = script.lower()
        forbidden_terms = ["do shell script", "delete ", "erase ", "shutdown", "restart"]
        matches = [term for term in forbidden_terms if term in lowered]
        if matches:
            return self._block("AppleScript contains forbidden operations.", matches)
        return SecurityDecision(SecurityDecisionType.ALLOW, "AppleScript passed safety checks.")

    def safe_subprocess_run(
        self,
        command: list[str],
        timeout: int = 10,
    ) -> subprocess.CompletedProcess[str]:
        if not command:
            raise ValueError("No subprocess command provided.")
        if command[0] not in {"osascript"}:
            raise PermissionError(f"Subprocess command '{command[0]}' is not allowed.")
        logger.info("security.subprocess.run", extra={"command": command})
        return subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout,
        )

    def is_application_allowed(self, app_name: str) -> bool:
        return self._normalize_app_name(app_name) in self.application_whitelist

    def extract_requested_application(self, raw_text: str) -> str | None:
        match = re.fullmatch(
            r"\s*(?:/open|open|launch|start|switch(?:\s+to)?|focus|activate)\s+(.+?)\s*",
            raw_text,
            re.IGNORECASE,
        )
        if not match:
            return None
        app_name = match.group(1).strip()
        if app_name.startswith(("http://", "https://")) or "." in app_name.split()[0]:
            return None
        return app_name

    def confirmation_prompt(self, raw_text: str, decision: SecurityDecision) -> str:
        return (
            "Confirmation required before executing this command.\n"
            f"Reason: {decision.reason}\n"
            f"Command: {raw_text}\n"
            f"Confirmation ID: {decision.confirmation_id}\n"
            f"Type: confirm {decision.confirmation_id}"
        )

    @staticmethod
    def parse_confirmation(raw_text: str) -> str | None:
        match = re.fullmatch(r"\s*confirm\s+([a-f0-9-]{8,})\s*", raw_text, re.IGNORECASE)
        return match.group(1) if match else None

    def _confirm(self, reason: str, matched_rules: list[str]) -> SecurityDecision:
        confirmation_id = str(uuid4())
        logger.warning(
            "security.confirmation_required",
            extra={"confirmation_id": confirmation_id, "reason": reason, "rules": matched_rules},
        )
        return SecurityDecision(
            SecurityDecisionType.CONFIRM,
            reason,
            confirmation_id=confirmation_id,
            matched_rules=matched_rules,
        )

    def _block(self, reason: str, matched_rules: list[str]) -> SecurityDecision:
        logger.warning("security.blocked", extra={"reason": reason, "rules": matched_rules})
        return SecurityDecision(SecurityDecisionType.BLOCK, reason, matched_rules=matched_rules)

    @staticmethod
    def _matched_patterns(text: str, patterns: list[str]) -> list[str]:
        return [pattern for pattern in patterns if re.search(pattern, text, re.IGNORECASE)]

    @staticmethod
    def _normalize_app_name(app_name: str) -> str:
        return " ".join(app_name.lower().strip().split())
