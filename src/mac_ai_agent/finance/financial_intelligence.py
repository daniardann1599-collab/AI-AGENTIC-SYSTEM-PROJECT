from __future__ import annotations

import logging
from pathlib import Path

from mac_ai_agent.finance.chart_analysis import ChartImageAnalyzer
from mac_ai_agent.finance.indicators import TechnicalIndicatorAnalyzer
from mac_ai_agent.finance.ocr_parsers import FinancialOCRParser
from mac_ai_agent.finance.summary import MarketSummaryGenerator

try:
    import matplotlib.pyplot as plt
except Exception:
    plt = None

try:
    import pandas as pd
except Exception as exc:
    pd = None
    PANDAS_IMPORT_ERROR = exc
else:
    PANDAS_IMPORT_ERROR = None


logger = logging.getLogger(__name__)


class FinancialIntelligence:
    def __init__(self, output_dir: Path, ocr_engine=None) -> None:
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.ocr_engine = ocr_engine
        self.indicators = TechnicalIndicatorAnalyzer()
        self.chart_analyzer = ChartImageAnalyzer()
        self.ocr_parser = FinancialOCRParser()
        self.summary_generator = MarketSummaryGenerator()

    def analyze_command(self, payload: str) -> tuple[str, dict]:
        cleaned = payload.strip()
        if not cleaned:
            return "Provide a CSV, image, text path, or finance command.", {}

        mode, path = self._parse_mode_and_path(cleaned)
        logger.info("finance.command", extra={"mode": mode, "path": str(path) if path else cleaned})

        if mode == "chart":
            result = self.analyze_chart_screenshot(path)
            return self.summary_generator.chart_summary(result), result.to_dict()

        if mode == "dashboard":
            result = self.parse_dashboard(path)
            return self.summary_generator.parsed_text_summary(result), result.to_dict()

        if mode == "portfolio":
            result = self.extract_portfolio_table(path)
            return self.summary_generator.parsed_text_summary(result), result.to_dict()

        if mode == "summary":
            return self.market_summary(path)

        if path and path.suffix.lower() in {".png", ".jpg", ".jpeg", ".bmp", ".tiff"}:
            result = self.analyze_chart_screenshot(path)
            return self.summary_generator.chart_summary(result), result.to_dict()

        if path and path.suffix.lower() in {".txt", ".md"}:
            result = self.ocr_parser.parse_file_text(path, mode="dashboard")
            return self.summary_generator.parsed_text_summary(result), result.to_dict()

        if path and path.suffix.lower() == ".csv":
            return self.market_summary(path)

        return (
            "Unsupported finance input. Try: 'chart path/to/image.png', "
            "'dashboard path/to/text-or-image', 'portfolio path/to/text-or-image', "
            "or 'summary path/to/prices.csv'.",
            {},
        )

    def summarize_csv(self, csv_path: Path) -> str:
        message, _ = self.market_summary(csv_path)
        return message

    def market_summary(self, csv_path: Path) -> tuple[str, dict]:
        result = self.indicators.analyze_csv(csv_path)
        chart_path = self._try_create_close_chart(csv_path)
        message = self.summary_generator.technical_summary(result)
        if chart_path:
            message += f"\nGenerated historical close chart: {chart_path}"
        data = result.to_dict()
        if chart_path:
            data["path"] = str(chart_path)
            data["chart_path"] = str(chart_path)
        return message, data

    def analyze_chart_screenshot(self, image_path: Path):
        return self.chart_analyzer.analyze(image_path)

    def parse_dashboard(self, path: Path):
        text = self._text_from_path(path)
        return self.ocr_parser.parse_dashboard_text(text, source=str(path))

    def extract_portfolio_table(self, path: Path):
        text = self._text_from_path(path)
        return self.ocr_parser.parse_portfolio_table(text, source=str(path))

    def _text_from_path(self, path: Path) -> str:
        if not path.exists():
            raise FileNotFoundError(f"Financial text/image source not found: {path}")
        if path.suffix.lower() in {".txt", ".md", ".csv"}:
            return path.read_text(encoding="utf-8")
        if self.ocr_engine is None:
            raise RuntimeError("OCR engine is not configured for image-based financial parsing.")
        return self.ocr_engine.read_text(path)

    def _try_create_close_chart(self, csv_path: Path) -> Path | None:
        if pd is None or plt is None or not csv_path.exists():
            return None

        frame = pd.read_csv(csv_path)
        close_column = self._find_column(frame, "close")
        if close_column is None:
            close_column = self._find_column(frame, "price")
        if close_column is None:
            return None

        chart_path = self.output_dir / f"{csv_path.stem}_close.png"
        plt.figure(figsize=(8, 4))
        frame[close_column].plot(title=f"{csv_path.stem} close price")
        plt.tight_layout()
        plt.savefig(chart_path)
        plt.close()
        return chart_path

    @staticmethod
    def _parse_mode_and_path(payload: str) -> tuple[str, Path | None]:
        parts = payload.split(maxsplit=1)
        if len(parts) == 2 and parts[0].lower() in {"chart", "dashboard", "portfolio", "summary"}:
            return parts[0].lower(), Path(parts[1]).expanduser()
        return "auto", Path(payload).expanduser()

    @staticmethod
    def _find_column(frame, expected_name: str) -> str | None:
        for column in frame.columns:
            if str(column).lower().strip() == expected_name:
                return str(column)
        return None
