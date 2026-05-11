import logging
import re
from pathlib import Path

from mac_ai_agent.finance.models import (
    FinanceAssumption,
    FinanceObservation,
    ParsedFinancialText,
    PortfolioPosition,
)


logger = logging.getLogger(__name__)


class FinancialOCRParser:
    SYMBOL_PATTERN = re.compile(r"\b[A-Z]{1,5}(?:\.[A-Z])?\b")
    PERCENT_PATTERN = re.compile(r"[-+]?\d+(?:\.\d+)?%")
    MONEY_PATTERN = re.compile(r"[$€£]?\s*[-+]?\d{1,3}(?:,\d{3})*(?:\.\d+)?")

    def parse_dashboard_text(self, text: str, source: str = "ocr_text") -> ParsedFinancialText:
        logger.info("finance.ocr.dashboard_parse", extra={"source": source, "length": len(text)})
        observations: list[FinanceObservation] = []

        symbols = sorted(set(self.SYMBOL_PATTERN.findall(text)))
        percentages = self.PERCENT_PATTERN.findall(text)
        money_values = self.MONEY_PATTERN.findall(text)

        if symbols:
            observations.append(FinanceObservation("symbols_detected", ", ".join(symbols[:20]), source))
        if percentages:
            observations.append(FinanceObservation("percent_values_detected", ", ".join(percentages[:20]), source))
        if money_values:
            observations.append(FinanceObservation("numeric_price_like_values", ", ".join(money_values[:20]), source))

        return ParsedFinancialText(
            source=source,
            raw_text=text,
            observations=observations,
            assumptions=[
                FinanceAssumption("OCR parsing may confuse tickers, labels, and short uppercase words.", 0.7),
                FinanceAssumption("Detected values are observations from visible text, not verified market data.", 0.9),
            ],
        )

    def parse_portfolio_table(self, text: str, source: str = "ocr_text") -> ParsedFinancialText:
        logger.info("finance.ocr.portfolio_parse", extra={"source": source, "length": len(text)})
        positions: list[PortfolioPosition] = []
        observations: list[FinanceObservation] = []

        for line in text.splitlines():
            parsed = self._parse_position_line(line)
            if parsed:
                positions.append(parsed)

        if positions:
            observations.append(FinanceObservation("portfolio_rows_detected", str(len(positions)), source))
        else:
            observations.append(FinanceObservation("portfolio_rows_detected", "0", source))

        return ParsedFinancialText(
            source=source,
            raw_text=text,
            observations=observations,
            positions=positions,
            assumptions=[
                FinanceAssumption("Portfolio rows are parsed heuristically from OCR text and may require manual verification.", 0.8)
            ],
        )

    def parse_file_text(self, path: Path, mode: str) -> ParsedFinancialText:
        text = path.read_text(encoding="utf-8")
        if mode == "portfolio":
            return self.parse_portfolio_table(text, source=str(path))
        return self.parse_dashboard_text(text, source=str(path))

    def _parse_position_line(self, line: str) -> PortfolioPosition | None:
        cleaned = " ".join(line.split())
        if not cleaned:
            return None
        symbol_match = self.SYMBOL_PATTERN.search(cleaned)
        if not symbol_match:
            return None

        numbers = [self._to_float(match.group(0)) for match in self.MONEY_PATTERN.finditer(cleaned)]
        numbers = [number for number in numbers if number is not None]
        percent_match = self.PERCENT_PATTERN.search(cleaned)

        if len(numbers) < 2 and percent_match is None:
            return None

        return PortfolioPosition(
            symbol=symbol_match.group(0),
            quantity=numbers[0] if len(numbers) >= 1 else None,
            price=numbers[1] if len(numbers) >= 2 else None,
            market_value=numbers[2] if len(numbers) >= 3 else None,
            change_percent=self._to_float(percent_match.group(0).replace("%", "")) if percent_match else None,
        )

    @staticmethod
    def _to_float(value: str) -> float | None:
        cleaned = value.replace("$", "").replace("€", "").replace("£", "").replace(",", "").strip()
        try:
            return float(cleaned)
        except ValueError:
            return None
