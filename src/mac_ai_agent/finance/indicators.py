from __future__ import annotations

import logging
from pathlib import Path

from mac_ai_agent.finance.models import (
    FinanceAssumption,
    FinanceObservation,
    IndicatorInterpretation,
    PriceLevel,
    TechnicalAnalysisResult,
)

try:
    import pandas as pd
except Exception as exc:
    pd = None
    PANDAS_IMPORT_ERROR = exc
else:
    PANDAS_IMPORT_ERROR = None


logger = logging.getLogger(__name__)


class TechnicalIndicatorAnalyzer:
    def analyze_csv(self, csv_path: Path) -> TechnicalAnalysisResult:
        if not csv_path.exists():
            raise FileNotFoundError(f"Financial data file not found: {csv_path}")
        if pd is None:
            return self._unavailable_result(f"pandas unavailable: {PANDAS_IMPORT_ERROR}")

        frame = pd.read_csv(csv_path)
        return self.analyze_frame(frame)

    def analyze_frame(self, frame) -> TechnicalAnalysisResult:
        close_column = self._find_column(frame, ["close", "last", "price", "adj close"])
        observations = [
            FinanceObservation("rows", str(len(frame)), "dataset"),
            FinanceObservation("columns", ", ".join(map(str, frame.columns)), "dataset"),
        ]
        assumptions = [
            FinanceAssumption(
                "Technical indicators describe historical data only; they are not predictions.",
                1.0,
            )
        ]

        if close_column is None or len(frame) == 0:
            unavailable = IndicatorInterpretation(
                name="unavailable",
                value=None,
                interpretation="No usable close/price column was found.",
                observation="The dataset could not be evaluated for price-based indicators.",
            )
            return TechnicalAnalysisResult(
                rows=len(frame),
                close_column=None,
                trend=unavailable,
                rsi=unavailable,
                macd=unavailable,
                moving_average=unavailable,
                observations=observations,
                assumptions=assumptions,
            )

        prices = pd.to_numeric(frame[close_column], errors="coerce").dropna()
        if prices.empty:
            unavailable = IndicatorInterpretation(
                name="unavailable",
                value=None,
                interpretation="The close/price column did not contain numeric values.",
                observation=f"Column '{close_column}' exists but could not be converted to prices.",
            )
            return TechnicalAnalysisResult(
                rows=len(frame),
                close_column=close_column,
                trend=unavailable,
                rsi=unavailable,
                macd=unavailable,
                moving_average=unavailable,
                observations=observations,
                assumptions=assumptions,
            )

        return TechnicalAnalysisResult(
            rows=len(frame),
            close_column=close_column,
            trend=self._trend(prices),
            rsi=self._rsi(prices),
            macd=self._macd(prices),
            moving_average=self._moving_average(prices),
            support_levels=self._levels(prices, "support"),
            resistance_levels=self._levels(prices, "resistance"),
            observations=observations,
            assumptions=assumptions,
        )

    def _trend(self, prices) -> IndicatorInterpretation:
        if len(prices) < 2:
            return IndicatorInterpretation("trend", None, "Not enough data.", "Fewer than two prices were available.")

        first = float(prices.iloc[0])
        last = float(prices.iloc[-1])
        change_percent = ((last - first) / first * 100) if first else 0.0
        if change_percent > 2:
            interpretation = "Historical series has an upward bias over the sample."
        elif change_percent < -2:
            interpretation = "Historical series has a downward bias over the sample."
        else:
            interpretation = "Historical series is broadly sideways over the sample."

        return IndicatorInterpretation(
            name="trend",
            value=round(change_percent, 2),
            interpretation=interpretation,
            observation=f"First price {first:.4f}; last price {last:.4f}; sample change {change_percent:.2f}%.",
            assumption="Uses first-to-last sample change as a simple trend estimate.",
        )

    def _rsi(self, prices, period: int = 14) -> IndicatorInterpretation:
        if len(prices) <= period:
            return IndicatorInterpretation("RSI", None, "Not enough data for RSI.", f"Need more than {period} prices.")

        delta = prices.diff()
        gain = delta.clip(lower=0).rolling(period).mean()
        loss = -delta.clip(upper=0).rolling(period).mean()
        rs = gain / loss.replace(0, float("nan"))
        rsi = 100 - (100 / (1 + rs))
        latest = float(rsi.dropna().iloc[-1]) if not rsi.dropna().empty else None

        if latest is None:
            interpretation = "RSI could not be calculated reliably."
        elif latest >= 70:
            interpretation = "RSI is in a commonly watched overbought zone."
        elif latest <= 30:
            interpretation = "RSI is in a commonly watched oversold zone."
        else:
            interpretation = "RSI is in a neutral middle range."

        return IndicatorInterpretation(
            name="RSI",
            value=round(latest, 2) if latest is not None else None,
            interpretation=interpretation,
            observation=f"Latest RSI({period}) is {latest:.2f}." if latest is not None else "RSI unavailable.",
            assumption="Uses standard 30/70 reference zones; this is descriptive, not predictive.",
        )

    def _macd(self, prices) -> IndicatorInterpretation:
        if len(prices) < 35:
            return IndicatorInterpretation("MACD", None, "Not enough data for MACD.", "Need roughly 35+ prices.")

        ema_12 = prices.ewm(span=12, adjust=False).mean()
        ema_26 = prices.ewm(span=26, adjust=False).mean()
        macd = ema_12 - ema_26
        signal = macd.ewm(span=9, adjust=False).mean()
        histogram = macd - signal
        latest = float(histogram.iloc[-1])

        if latest > 0:
            interpretation = "MACD histogram is positive, showing recent momentum above the signal line."
        elif latest < 0:
            interpretation = "MACD histogram is negative, showing recent momentum below the signal line."
        else:
            interpretation = "MACD histogram is near zero."

        return IndicatorInterpretation(
            name="MACD",
            value=round(latest, 4),
            interpretation=interpretation,
            observation=f"Latest MACD histogram value is {latest:.4f}.",
            assumption="MACD is a lagging momentum indicator and does not guarantee future movement.",
        )

    def _moving_average(self, prices) -> IndicatorInterpretation:
        if len(prices) < 20:
            return IndicatorInterpretation("moving_average", None, "Not enough data for moving averages.", "Need 20+ prices.")

        latest = float(prices.iloc[-1])
        ma_20 = float(prices.rolling(20).mean().iloc[-1])
        ma_50 = float(prices.rolling(50).mean().iloc[-1]) if len(prices) >= 50 else None

        if latest > ma_20 and (ma_50 is None or latest > ma_50):
            interpretation = "Latest price is above available moving averages."
        elif latest < ma_20 and (ma_50 is None or latest < ma_50):
            interpretation = "Latest price is below available moving averages."
        else:
            interpretation = "Latest price is mixed relative to moving averages."

        observation = f"Latest price {latest:.4f}; MA20 {ma_20:.4f}"
        if ma_50 is not None:
            observation += f"; MA50 {ma_50:.4f}"

        return IndicatorInterpretation(
            name="moving_average",
            value=round(ma_20, 4),
            interpretation=interpretation,
            observation=observation,
            assumption="Moving averages are lagging reference levels, not forecasts.",
        )

    def _levels(self, prices, kind: str) -> list[PriceLevel]:
        if prices.empty:
            return []
        quantiles = [0.1, 0.25] if kind == "support" else [0.75, 0.9]
        return [
            PriceLevel(
                label=f"{kind}_{int(quantile * 100)}pct",
                value=round(float(prices.quantile(quantile)), 4),
                source="historical price quantile approximation",
            )
            for quantile in quantiles
        ]

    @staticmethod
    def _find_column(frame, candidates: list[str]) -> str | None:
        normalized = {str(column).lower().strip(): str(column) for column in frame.columns}
        for candidate in candidates:
            if candidate in normalized:
                return normalized[candidate]
        return None

    @staticmethod
    def _unavailable_result(reason: str) -> TechnicalAnalysisResult:
        unavailable = IndicatorInterpretation("unavailable", None, reason, reason)
        return TechnicalAnalysisResult(
            rows=0,
            close_column=None,
            trend=unavailable,
            rsi=unavailable,
            macd=unavailable,
            moving_average=unavailable,
            assumptions=[FinanceAssumption("Analysis could not run because a dependency is unavailable.", 1.0)],
        )
