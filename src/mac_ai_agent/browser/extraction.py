import re


class PageExtractor:
    @staticmethod
    async def visible_text(page, max_chars: int = 8_000) -> str:
        try:
            text = await page.locator("body").inner_text(timeout=5_000)
        except Exception:
            text = await page.content()
        return PageExtractor.clean_text(text)[:max_chars]

    @staticmethod
    async def headings(page, limit: int = 12) -> list[str]:
        headings = await page.locator("h1, h2, h3").all_inner_texts()
        return [PageExtractor.clean_text(item) for item in headings if item.strip()][:limit]

    @staticmethod
    async def links(page, limit: int = 12) -> list[dict[str, str]]:
        items = await page.locator("a").evaluate_all(
            """
            links => links
                .map(link => ({ text: link.innerText || "", href: link.href || "" }))
                .filter(link => link.text.trim() && link.href)
                .slice(0, 40)
            """
        )
        cleaned: list[dict[str, str]] = []
        for item in items:
            text = PageExtractor.clean_text(str(item.get("text", "")))
            href = str(item.get("href", ""))
            if text and href:
                cleaned.append({"text": text[:140], "href": href})
            if len(cleaned) >= limit:
                break
        return cleaned

    @staticmethod
    def summarize_text(text: str, title: str = "", max_lines: int = 8) -> str:
        compact = PageExtractor.clean_text(text)
        sentences = re.split(r"(?<=[.!?])\s+", compact)
        useful = [sentence.strip() for sentence in sentences if len(sentence.strip()) > 35]
        selected = useful[:max_lines]
        if not selected and compact:
            selected = [compact[:700]]

        lines = []
        if title:
            lines.append(f"Page: {title}")
        lines.extend(f"- {sentence}" for sentence in selected)
        return "\n".join(lines) if lines else "No readable page content found."

    @staticmethod
    def clean_text(text: str) -> str:
        return re.sub(r"\s+", " ", text).strip()
