import re
from typing import Optional
from mac_ai_agent.core.events import AgentCommand
from mac_ai_agent.agent.intent_interpreter import IntentInterpreter


class CommandParser:
    def __init__(self, interpreter: Optional[IntentInterpreter] = None) -> None:
        self.interpreter = interpreter

    def parse_many(self, raw_text: str) -> list[AgentCommand]:
        parts = self._split_sequential_request(raw_text)
        return [self.parse(part) for part in parts]

    def parse(self, raw_text: str) -> AgentCommand:
        cleaned = raw_text.strip()
        lower_text = cleaned.lower()

        if not cleaned:
            return AgentCommand(raw_text=raw_text, intent="empty", payload="")

        # Slash commands always take precedence and skip AI interpretation
        if cleaned.startswith("/"):
            return self._parse_slash_command(cleaned, raw_text)

        # Try AI interpretation first if available
        if self.interpreter:
            ai_result = self.interpreter.interpret(raw_text)
            if ai_result:
                return AgentCommand(
                    raw_text=raw_text,
                    intent=ai_result["intent"],
                    payload=ai_result["payload"]
                )

        # Fallback to rigid rule-based parsing
        return self._parse_rigid(cleaned, raw_text)

    def _parse_rigid(self, cleaned: str, raw_text: str) -> AgentCommand:
        lower_text = cleaned.lower()

        prefix_intents = {
            "ocr:": "ocr",
            "extract text:": "extract_text",
            "analyze screen:": "screen_analysis",
            "browser:": "browser",
            "finance:": "finance",
            "metatrader:": "metatrader",
            "workflow:": "workflow",
        }

        for prefix, intent in prefix_intents.items():
            if lower_text.startswith(prefix):
                return AgentCommand(
                    raw_text=raw_text,
                    intent=intent,
                    payload=cleaned[len(prefix):].strip(),
                )

        if lower_text in {"analyze screen", "analyze the screen", "screen analysis"}:
            return AgentCommand(raw_text=raw_text, intent="screen_analysis", payload="")

        if lower_text in {"analyze active window", "analyze current window"}:
            return AgentCommand(raw_text=raw_text, intent="screen_analysis", payload="active_window")

        if lower_text in {"extract text", "extract visible text", "read screen text"}:
            return AgentCommand(raw_text=raw_text, intent="extract_text", payload="")

        if lower_text.startswith(("extract text region ", "read text region ")):
            payload = re.sub(r"^(extract text|read text)\s+", "", cleaned, flags=re.IGNORECASE)
            return AgentCommand(raw_text=raw_text, intent="extract_text", payload=payload)

        if lower_text in {"summarize visible content", "summarize screen", "summarise visible content"}:
            return AgentCommand(raw_text=raw_text, intent="screen_summary", payload="")

        if match := re.fullmatch(r"(?:analyze|analyse)\s+chart\s+(.+)", cleaned, re.IGNORECASE):
            return AgentCommand(raw_text=raw_text, intent="finance", payload=f"chart {match.group(1).strip()}")

        if match := re.fullmatch(r"(?:parse|extract)\s+portfolio(?:\s+table)?\s+(.+)", cleaned, re.IGNORECASE):
            return AgentCommand(raw_text=raw_text, intent="finance", payload=f"portfolio {match.group(1).strip()}")

        if match := re.fullmatch(r"(?:parse|analyze|analyse)\s+(?:financial\s+)?dashboard\s+(.+)", cleaned, re.IGNORECASE):
            return AgentCommand(raw_text=raw_text, intent="finance", payload=f"dashboard {match.group(1).strip()}")

        if match := re.fullmatch(r"market\s+summary\s+(.+)", cleaned, re.IGNORECASE):
            return AgentCommand(raw_text=raw_text, intent="finance", payload=f"summary {match.group(1).strip()}")

        if match := re.fullmatch(
            r"(?:capture\s+)?chart\s+screenshot(?:s)?(?:\s+(?:for|of))?\s*(.*)",
            cleaned,
            re.IGNORECASE,
        ):
            query = match.group(1).strip() or "market"
            return AgentCommand(
                raw_text=raw_text,
                intent="browser",
                payload=f"capture chart screenshot for {query}",
            )

        if lower_text in {"screenshot", "take screenshot", "capture screenshot"}:
            return AgentCommand(raw_text=raw_text, intent="screenshot", payload="")

        if lower_text in {"active window screenshot", "screenshot active window", "capture active window"}:
            return AgentCommand(raw_text=raw_text, intent="screenshot", payload="active_window")

        if "screenshot" in lower_text or "screen shot" in lower_text:
            return AgentCommand(raw_text=raw_text, intent="screenshot", payload="")

        if lower_text.startswith(("open http://", "open https://", "go to http://", "go to https://")):
            url = cleaned.split(maxsplit=1)[1]
            if url.lower().startswith("to "):
                url = url[3:]
            return AgentCommand(raw_text=raw_text, intent="browser", payload=url.strip())

        if match := re.fullmatch(r"search\s+(.+?)\s+stock", cleaned, re.IGNORECASE):
            return AgentCommand(
                raw_text=raw_text,
                intent="browser",
                payload=f"google finance {match.group(1).strip()} stock",
            )

        if lower_text in {"summarize financial news", "summarise financial news", "financial news"}:
            return AgentCommand(raw_text=raw_text, intent="browser", payload="summarize financial news")

        if match := re.fullmatch(
            r"(?:summarize|summarise)\s+financial\s+news\s+(?:about|for)\s+(.+)",
            cleaned,
            re.IGNORECASE,
        ):
            return AgentCommand(
                raw_text=raw_text,
                intent="browser",
                payload=f"summarize financial news about {match.group(1).strip()}",
            )

        if lower_text.startswith("run workflow "):
            return AgentCommand(
                raw_text=raw_text,
                intent="workflow",
                payload=cleaned[len("run workflow "):].strip(),
            )

        if lower_text.startswith("run "):
            return AgentCommand(
                raw_text=raw_text,
                intent="workflow",
                payload=cleaned[len("run "):].strip(),
            )

        if lower_text.startswith("remember "):
            return AgentCommand(
                raw_text=raw_text,
                intent="remember",
                payload=cleaned[len("remember"):].strip(),
            )

        if lower_text in {"memory", "show memory", "show memories", "what do you remember"}:
            return AgentCommand(raw_text=raw_text, intent="memory", payload="")

        if lower_text in {"help", "tools", "what can you do"}:
            return AgentCommand(raw_text=raw_text, intent="help", payload="")

        return AgentCommand(raw_text=raw_text, intent="desktop", payload=cleaned)

    def _parse_slash_command(self, cleaned: str, raw_text: str) -> AgentCommand:
        command_name, _, payload = cleaned[1:].partition(" ")
        normalized = command_name.lower().strip()
        if normalized == "open":
            if payload.lower().startswith(("http://", "https://")):
                return AgentCommand(raw_text=raw_text, intent="browser", payload=payload.strip())
            return AgentCommand(
                raw_text=raw_text,
                intent="desktop",
                payload=f"open {payload.strip()}".strip(),
            )

        if normalized in {"analyze-screen", "analyze", "screen-analysis"}:
            return AgentCommand(raw_text=raw_text, intent="screen_analysis", payload=payload.strip())

        if normalized in {"extract-text", "read-screen", "screen-text"}:
            return AgentCommand(raw_text=raw_text, intent="extract_text", payload=payload.strip())

        if normalized in {"summarize-screen", "summarise-screen", "summarize-visible"}:
            return AgentCommand(raw_text=raw_text, intent="screen_summary", payload=payload.strip())

        browser_aliases = {
            "google-finance": "google finance",
            "finance-search": "google finance",
            "page-text": "extract text",
            "page-summary": "summarize",
            "browser-screenshot": "screenshot",
            "financial-news": "summarize financial news",
            "chart-screenshot": "capture chart screenshot for",
        }
        if normalized in browser_aliases:
            prefix = browser_aliases[normalized]
            return AgentCommand(
                raw_text=raw_text,
                intent="browser",
                payload=f"{prefix} {payload.strip()}".strip(),
            )

        slash_map = {
            "help": "help",
            "tools": "tools",
            "memory": "memory",
            "memories": "memory",
            "remember": "remember",
            "screenshot": "screenshot",
            "ocr": "ocr",
            "browser": "browser",
            "finance": "finance",
            "metatrader": "metatrader",
            "workflow": "workflow",
            "desktop": "desktop",
            "clear": "clear",
        }
        intent = slash_map.get(normalized, "unknown")
        return AgentCommand(raw_text=raw_text, intent=intent, payload=payload.strip())

    @staticmethod
    def _split_sequential_request(raw_text: str) -> list[str]:
        lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
        if len(lines) > 1:
            return lines

        normalized = re.sub(r"\s+(and\s+)?then\s+", "\n", raw_text, flags=re.IGNORECASE)
        parts = [part.strip(" .") for part in normalized.splitlines() if part.strip(" .")]
        return parts or [raw_text]
