import re

from mac_ai_agent.automation.models import AutomationAction, ScreenRegion


class AutomationCommandParser:
    def parse_many(self, instruction: str) -> list[AutomationAction]:
        parts = [
            part.strip()
            for part in re.split(r"\s+(?:and\s+)?then\s+|;", instruction, flags=re.IGNORECASE)
            if part.strip()
        ]
        return [self.parse(part) for part in parts]

    def parse(self, instruction: str) -> AutomationAction:
        cleaned = instruction.strip()
        lower_text = cleaned.lower()

        if not cleaned:
            return AutomationAction("noop", "No automation instruction was provided.")

        if match := re.fullmatch(r"(?:open|launch|start)\s+(?:app(?:lication)?\s+)?(.+)", cleaned, re.IGNORECASE):
            return AutomationAction("open_application", f"Open {match.group(1)}.", (match.group(1).strip(),))

        # Handle standalone app names (e.g. "Spotify") if it looks like a single app name
        if len(cleaned.split()) <= 3 and not any(kw in lower_text for kw in ["click", "type", "press", "scroll", "move"]):
             return AutomationAction("open_application", f"Open {cleaned}.", (cleaned,))

        if lower_text in {"switch window", "switch windows", "next window", "cycle window"}:
            return AutomationAction("switch_window", "Switch to the next window.")

        if match := re.fullmatch(r"(?:switch|focus|activate)(?:\s+to)?\s+(.+)", cleaned, re.IGNORECASE):
            return AutomationAction("switch_application", f"Switch to {match.group(1)}.", (match.group(1).strip(),))

        if match := re.fullmatch(r"(?:move|move mouse|move cursor)\s+(?:to\s+)?(\d+)\s*,?\s+(\d+)", cleaned, re.IGNORECASE):
            return AutomationAction("move_mouse", "Move mouse to screen position.", (int(match.group(1)), int(match.group(2))))

        if match := re.fullmatch(r"(?:click|left click)\s+(?:at\s+)?(\d+)\s*,?\s+(\d+)", cleaned, re.IGNORECASE):
            return AutomationAction("click", "Click a screen position.", (int(match.group(1)), int(match.group(2)), "left"))

        if match := re.fullmatch(r"right click\s+(?:at\s+)?(\d+)\s*,?\s+(\d+)", cleaned, re.IGNORECASE):
            return AutomationAction("click", "Right-click a screen position.", (int(match.group(1)), int(match.group(2)), "right"))

        if lower_text in {"click", "left click"}:
            return AutomationAction("click_current", "Click the current mouse position.", ("left",))

        if lower_text == "right click":
            return AutomationAction("click_current", "Right-click the current mouse position.", ("right",))

        if match := re.fullmatch(r"scroll\s+(up|down)(?:\s+(\d+))?", cleaned, re.IGNORECASE):
            direction = 1 if match.group(1).lower() == "up" else -1
            amount = int(match.group(2) or "5") * direction
            return AutomationAction("scroll", f"Scroll {match.group(1).lower()}.", (amount,))

        if match := re.fullmatch(r"scroll\s+(-?\d+)", cleaned, re.IGNORECASE):
            return AutomationAction("scroll", "Scroll by numeric amount.", (int(match.group(1)),))

        if match := re.fullmatch(r"(?:type|write)(?:\s+text)?\s+(.+)", cleaned, re.IGNORECASE):
            return AutomationAction("type_text", "Type text.", (self._strip_quotes(match.group(1)),))

        if match := re.fullmatch(r"(?:press|key)\s+(.+)", cleaned, re.IGNORECASE):
            return AutomationAction("press_key", "Press one key.", (match.group(1).strip(),))

        if match := re.fullmatch(r"hotkey\s+(.+)", cleaned, re.IGNORECASE):
            keys = tuple(part.strip() for part in re.split(r"[+, ]+", match.group(1)) if part.strip())
            return AutomationAction("hotkey", "Press a keyboard shortcut.", keys)

        if lower_text in {"screenshot", "take screenshot", "capture screenshot"}:
            return AutomationAction("screenshot", "Capture the full screen.")

        if match := re.fullmatch(
            r"(?:screenshot|capture)\s+region\s+(\d+)\s*,?\s+(\d+)\s*,?\s+(\d+)\s*,?\s+(\d+)",
            cleaned,
            re.IGNORECASE,
        ):
            region = ScreenRegion(
                int(match.group(1)),
                int(match.group(2)),
                int(match.group(3)),
                int(match.group(4)),
            )
            return AutomationAction("screenshot_region", "Capture a screen region.", (region,))

        if match := re.fullmatch(
            r"(?:(?:select|choose)\s+region|region\s+selection)\s+(\d+)\s*,?\s+(\d+)\s*,?\s+(\d+)\s*,?\s+(\d+)",
            cleaned,
            re.IGNORECASE,
        ):
            return AutomationAction(
                "select_region",
                "Select a rectangular region from two points.",
                (
                    int(match.group(1)),
                    int(match.group(2)),
                    int(match.group(3)),
                    int(match.group(4)),
                ),
            )

        if lower_text == "search google":
            return AutomationAction("search_google", "Open Google in Safari.", ("",))

        if match := re.fullmatch(r"search\s+google(?:\s+for)?\s+(.+)", cleaned, re.IGNORECASE):
            return AutomationAction("search_google", "Search Google in Safari.", (match.group(1).strip(),))

        return AutomationAction("unknown", "Unsupported automation instruction.", (cleaned,))

    @staticmethod
    def _strip_quotes(value: str) -> str:
        stripped = value.strip()
        if len(stripped) >= 2 and stripped[0] == stripped[-1] and stripped[0] in {"'", '"'}:
            return stripped[1:-1]
        return stripped
