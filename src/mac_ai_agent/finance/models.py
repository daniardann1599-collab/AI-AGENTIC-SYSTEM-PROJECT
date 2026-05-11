from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class FinanceObservation:
    label: str
    value: str
    source: str


@dataclass(frozen=True)
class FinanceAssumption:
    text: str
    confidence: float


@dataclass(frozen=True)
class PriceLevel:
    label: str
    value: float | None
    source: str


@dataclass(frozen=True)
class IndicatorInterpretation:
    name: str
    value: float | None
    interpretation: str
    observation: str
    assumption: str = ""


@dataclass(frozen=True)
class TechnicalAnalysisResult:
    rows: int
    close_column: str | None
    trend: IndicatorInterpretation
    rsi: IndicatorInterpretation
    macd: IndicatorInterpretation
    moving_average: IndicatorInterpretation
    support_levels: list[PriceLevel] = field(default_factory=list)
    resistance_levels: list[PriceLevel] = field(default_factory=list)
    observations: list[FinanceObservation] = field(default_factory=list)
    assumptions: list[FinanceAssumption] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "rows": self.rows,
            "close_column": self.close_column,
            "trend": self.trend.__dict__,
            "rsi": self.rsi.__dict__,
            "macd": self.macd.__dict__,
            "moving_average": self.moving_average.__dict__,
            "support_levels": [level.__dict__ for level in self.support_levels],
            "resistance_levels": [level.__dict__ for level in self.resistance_levels],
            "observations": [item.__dict__ for item in self.observations],
            "assumptions": [item.__dict__ for item in self.assumptions],
        }


@dataclass(frozen=True)
class ChartImageAnalysis:
    image_path: Path
    trend: str
    support_levels: list[PriceLevel]
    resistance_levels: list[PriceLevel]
    observations: list[FinanceObservation]
    assumptions: list[FinanceAssumption]

    def to_dict(self) -> dict[str, Any]:
        return {
            "image_path": str(self.image_path),
            "trend": self.trend,
            "support_levels": [level.__dict__ for level in self.support_levels],
            "resistance_levels": [level.__dict__ for level in self.resistance_levels],
            "observations": [item.__dict__ for item in self.observations],
            "assumptions": [item.__dict__ for item in self.assumptions],
        }


@dataclass(frozen=True)
class PortfolioPosition:
    symbol: str
    quantity: float | None = None
    price: float | None = None
    market_value: float | None = None
    change_percent: float | None = None


@dataclass(frozen=True)
class ParsedFinancialText:
    source: str
    raw_text: str
    observations: list[FinanceObservation]
    positions: list[PortfolioPosition] = field(default_factory=list)
    assumptions: list[FinanceAssumption] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "raw_text": self.raw_text,
            "observations": [item.__dict__ for item in self.observations],
            "positions": [item.__dict__ for item in self.positions],
            "assumptions": [item.__dict__ for item in self.assumptions],
        }
