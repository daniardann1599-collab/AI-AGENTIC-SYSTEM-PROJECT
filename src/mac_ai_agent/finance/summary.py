from mac_ai_agent.finance.models import ChartImageAnalysis, ParsedFinancialText, TechnicalAnalysisResult


class MarketSummaryGenerator:
    def technical_summary(self, result: TechnicalAnalysisResult) -> str:
        lines = [
            "Market data observations:",
            f"- Rows analyzed: {result.rows}",
            f"- Price column: {result.close_column or 'not found'}",
            f"- Trend: {result.trend.interpretation} ({result.trend.observation})",
            f"- RSI: {result.rsi.interpretation} ({result.rsi.observation})",
            f"- MACD: {result.macd.interpretation} ({result.macd.observation})",
            f"- Moving averages: {result.moving_average.interpretation} ({result.moving_average.observation})",
        ]
        if result.support_levels:
            lines.append("- Approx support: " + ", ".join(self._format_level(level) for level in result.support_levels))
        if result.resistance_levels:
            lines.append("- Approx resistance: " + ", ".join(self._format_level(level) for level in result.resistance_levels))

        lines.append("Assumptions and limits:")
        lines.extend(f"- {item.text}" for item in result.assumptions)
        return "\n".join(lines)

    def chart_summary(self, result: ChartImageAnalysis) -> str:
        lines = [
            f"Chart screenshot observations: {result.image_path}",
            f"- Visual trend estimate: {result.trend}",
        ]
        if result.support_levels:
            lines.append("- Visual support candidates: " + ", ".join(level.source for level in result.support_levels))
        if result.resistance_levels:
            lines.append("- Visual resistance candidates: " + ", ".join(level.source for level in result.resistance_levels))
        lines.append("Assumptions and limits:")
        lines.extend(f"- {item.text}" for item in result.assumptions)
        return "\n".join(lines)

    def parsed_text_summary(self, result: ParsedFinancialText) -> str:
        lines = [f"Financial OCR/text observations from {result.source}:"]
        if result.observations:
            lines.extend(f"- {item.label}: {item.value}" for item in result.observations)
        if result.positions:
            lines.append("Portfolio rows:")
            for position in result.positions[:20]:
                lines.append(
                    "- "
                    f"{position.symbol}: qty={position.quantity}, price={position.price}, "
                    f"value={position.market_value}, change%={position.change_percent}"
                )
        lines.append("Assumptions and limits:")
        lines.extend(f"- {item.text}" for item in result.assumptions)
        return "\n".join(lines)

    @staticmethod
    def _format_level(level) -> str:
        value = "n/a" if level.value is None else f"{level.value:.4f}"
        return f"{level.label}={value}"
