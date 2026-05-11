from mac_ai_agent.finance.ocr_parsers import FinancialOCRParser


def test_dashboard_parser_extracts_symbols_and_percentages() -> None:
    text = "AAPL 192.45 +1.2% TSLA 245.00 -0.8% Market Value $12,300"

    result = FinancialOCRParser().parse_dashboard_text(text)

    labels = {item.label: item.value for item in result.observations}
    assert "AAPL" in labels["symbols_detected"]
    assert "+1.2%" in labels["percent_values_detected"]


def test_portfolio_parser_extracts_positions() -> None:
    text = "AAPL 10 192.45 1924.50 +1.2%\nTSLA 3 245.00 735.00 -0.8%"

    result = FinancialOCRParser().parse_portfolio_table(text)

    assert len(result.positions) == 2
    assert result.positions[0].symbol == "AAPL"
    assert result.positions[0].quantity == 10
