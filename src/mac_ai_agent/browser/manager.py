from datetime import datetime
import logging
from pathlib import Path
from urllib.parse import quote_plus

from mac_ai_agent.browser.extraction import PageExtractor
from mac_ai_agent.browser.models import BrowserResult

try:
    from playwright.async_api import async_playwright
except Exception as exc:
    async_playwright = None
    PLAYWRIGHT_IMPORT_ERROR = exc
else:
    PLAYWRIGHT_IMPORT_ERROR = None


logger = logging.getLogger(__name__)


class BrowserManager:
    def __init__(self, headless: bool, screenshot_dir: Path) -> None:
        self.headless = headless
        self.screenshot_dir = screenshot_dir
        self.screenshot_dir.mkdir(parents=True, exist_ok=True)
        self.extractor = PageExtractor()
        self._playwright = None
        self._browser = None

    async def _get_browser(self, playwright):
        if self._browser is None:
            self._browser = await playwright.firefox.launch(headless=self.headless)
        return self._browser

    async def open_url(self, url: str) -> BrowserResult:
        return await self._with_page(url, self._open_result)

    async def extract_visible_text(self, url: str) -> BrowserResult:
        async def action(page, final_url: str) -> BrowserResult:
            title = await page.title()
            text = await self.extractor.visible_text(page)
            return BrowserResult(
                success=True,
                message=f"Extracted {len(text)} visible characters from {title or final_url}.",
                url=final_url,
                title=title,
                text=text,
            )

        return await self._with_page(url, action)

    async def summarize_page(self, url: str) -> BrowserResult:
        async def action(page, final_url: str) -> BrowserResult:
            title = await page.title()
            text = await self.extractor.visible_text(page, max_chars=12_000)
            headings = await self.extractor.headings(page)
            links = await self.extractor.links(page)
            summary = self.extractor.summarize_text(text, title=title)
            return BrowserResult(
                success=True,
                message=summary,
                url=final_url,
                title=title,
                text=text[:2_000],
                data={"headings": headings, "links": links},
            )

        return await self._with_page(url, action)

    async def capture_screenshot(self, url: str, prefix: str = "browser") -> BrowserResult:
        async def action(page, final_url: str) -> BrowserResult:
            title = await page.title()
            path = self._screenshot_path(prefix)
            await page.screenshot(path=str(path), full_page=True)
            return BrowserResult(
                success=True,
                message=f"Browser screenshot saved to {path}.",
                url=final_url,
                title=title,
                screenshot_path=path,
            )

        return await self._with_page(url, action)

    async def search_google_finance(self, query: str) -> BrowserResult:
        url = f"https://www.google.com/finance/search?q={quote_plus(query)}"
        result = await self.summarize_page(url)
        return BrowserResult(
            success=result.success,
            message=f"Google Finance search for '{query}'.\n{result.message}",
            url=result.url,
            title=result.title,
            text=result.text,
            data={"query": query, **result.data},
        )

    async def search_google(self, query: str) -> BrowserResult:
        url = f"https://www.google.com/search?q={quote_plus(query)}"
        result = await self.summarize_page(url)
        return BrowserResult(
            success=result.success,
            message=f"Google Search for '{query}'.\n{result.message}",
            url=result.url,
            title=result.title,
            text=result.text,
            data={"query": query, **result.data},
        )

    async def summarize_financial_news(self, query: str = "financial markets") -> BrowserResult:
        url = f"https://news.google.com/search?q={quote_plus(query)}"
        result = await self.summarize_page(url)
        return BrowserResult(
            success=result.success,
            message=f"Financial news summary for '{query}'.\n{result.message}",
            url=result.url,
            title=result.title,
            text=result.text,
            data={"query": query, **result.data},
        )

    async def capture_google_finance_chart(self, query: str) -> BrowserResult:
        url = f"https://www.google.com/finance/search?q={quote_plus(query)}"
        result = await self.capture_screenshot(url, prefix="google_finance_chart")
        return BrowserResult(
            success=result.success,
            message=f"Captured Google Finance chart/search screenshot for '{query}'.\n{result.message}",
            url=result.url,
            title=result.title,
            screenshot_path=result.screenshot_path,
            data={"query": query},
        )

    async def _with_page(self, url: str, action) -> BrowserResult:
        if async_playwright is None:
            return BrowserResult(
                success=False,
                message=f"Browser automation is unavailable: {PLAYWRIGHT_IMPORT_ERROR}",
                url=url,
                data={"degraded": True},
            )
        if not url:
            return BrowserResult(False, "Provide a URL or browser research query.")

        final_url = self._normalize_url(url)
        logger.info("browser.navigate", extra={"url": final_url, "headless": self.headless})
        
        if self._playwright is None:
            self._playwright = await async_playwright().start()
            
        browser = await self._get_browser(self._playwright)
        page = await browser.new_page(viewport={"width": 1440, "height": 950})
        
        try:
            await page.goto(final_url, wait_until="domcontentloaded", timeout=30_000)
            await page.wait_for_load_state("networkidle", timeout=8_000)
        except Exception as exc:
            logger.warning("browser.load_state.warning", extra={"url": final_url, "error": str(exc)})
            
        result = await action(page, page.url)
        # We NO LONGER close the browser or page immediately, as requested.
        # But we should probably keep track of pages if we want to close them later.
        # For now, we just return and let it stay.
        return result

    @staticmethod
    async def _open_result(page, final_url: str) -> BrowserResult:
        title = await page.title()
        return BrowserResult(
            success=True,
            message=f"Opened {final_url}. Page title: {title or 'Untitled'}",
            url=final_url,
            title=title,
        )

    @staticmethod
    def _normalize_url(url: str) -> str:
        cleaned = url.strip()
        if cleaned.startswith(("http://", "https://")):
            return cleaned
        return f"https://{cleaned}"

    def _screenshot_path(self, prefix: str) -> Path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_prefix = "".join(char if char.isalnum() or char in {"_", "-"} else "_" for char in prefix)
        return self.screenshot_dir / f"{safe_prefix}_{timestamp}.png"
