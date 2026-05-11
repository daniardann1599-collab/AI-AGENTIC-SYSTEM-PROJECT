import logging
from pathlib import Path
import re

from mac_ai_agent.browser.manager import BrowserManager
from mac_ai_agent.browser.models import BrowserResult


logger = logging.getLogger(__name__)


class BrowserAutomation:
    def __init__(self, headless: bool, screenshot_dir: Path) -> None:
        self.manager = BrowserManager(headless=headless, screenshot_dir=screenshot_dir)

    async def open_url(self, url: str) -> str:
        result = await self.manager.open_url(url)
        return result.message

    async def run_command(self, instruction: str) -> BrowserResult:
        cleaned = instruction.strip()
        lower_text = cleaned.lower()
        logger.info("browser.command", extra={"instruction": cleaned})

        if not cleaned:
            return BrowserResult(False, "Provide a browser command or URL.")

        if self._looks_like_url(cleaned):
            return await self.manager.open_url(cleaned)

        if match := re.fullmatch(r"(?:open|navigate|go to)\s+(.+)", cleaned, re.IGNORECASE):
            return await self.manager.open_url(match.group(1).strip())

        if match := re.fullmatch(r"(?:extract text|visible text|text)\s+(.+)", cleaned, re.IGNORECASE):
            return await self.manager.extract_visible_text(match.group(1).strip())

        if match := re.fullmatch(r"(?:summarize|summarise|summary)\s+(.+)", cleaned, re.IGNORECASE):
            return await self.manager.summarize_page(match.group(1).strip())

        if match := re.fullmatch(r"(?:screenshot|capture screenshot)\s+(.+)", cleaned, re.IGNORECASE):
            return await self.manager.capture_screenshot(match.group(1).strip())

        if match := re.fullmatch(
            r"(?:google finance|finance search|search google finance(?: for)?)\s+(.+)",
            cleaned,
            re.IGNORECASE,
        ):
            return await self.manager.search_google_finance(match.group(1).strip())

        if match := re.fullmatch(r"(?:stock|search stock)\s+(.+)", cleaned, re.IGNORECASE):
            return await self.manager.search_google_finance(match.group(1).strip())

        if match := re.fullmatch(r"(?:search|google|search google(?:\s+for)?)\s+(.+)", cleaned, re.IGNORECASE):
            return await self.manager.search_google(match.group(1).strip())

        if lower_text in {"financial news", "summarize financial news", "summarise financial news"}:
            return await self.manager.summarize_financial_news()

        if match := re.fullmatch(
            r"(?:financial news|summarize financial news|summarise financial news)(?:\s+(?:about|for))?\s+(.+)",
            cleaned,
            re.IGNORECASE,
        ):
            return await self.manager.summarize_financial_news(match.group(1).strip())

        if match := re.fullmatch(
            r"(?:capture chart screenshot|chart screenshot|capture chart|chart)(?:\s+(?:for|of))?\s+(.+)",
            cleaned,
            re.IGNORECASE,
        ):
            return await self.manager.capture_google_finance_chart(match.group(1).strip())

        # Fallback: if it's not a URL and doesn't match anything else, treat it as a Google search
        logger.info("browser.command.fallback_to_search", extra={"query": cleaned})
        return await self.manager.search_google(cleaned)

    @staticmethod
    def _looks_like_url(value: str) -> bool:
        return value.startswith(("http://", "https://")) or "." in value.split()[0]
