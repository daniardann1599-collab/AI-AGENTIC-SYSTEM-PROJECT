from mac_ai_agent.agent.command_parser import CommandParser


def test_parser_detects_screenshot() -> None:
    command = CommandParser().parse("screenshot")

    assert command.intent == "screenshot"
    assert command.payload == ""


def test_parser_detects_prefixed_payload() -> None:
    command = CommandParser().parse("browser: https://example.com")

    assert command.intent == "browser"
    assert command.payload == "https://example.com"


def test_parser_detects_slash_command() -> None:
    command = CommandParser().parse("/workflow daily_market_check")

    assert command.intent == "workflow"
    assert command.payload == "daily_market_check"


def test_parser_splits_sequential_requests() -> None:
    commands = CommandParser().parse_many("take a screenshot then show memories")

    assert [command.intent for command in commands] == ["screenshot", "memory"]


def test_parser_detects_screen_analysis_commands() -> None:
    parser = CommandParser()

    assert parser.parse("analyze screen").intent == "screen_analysis"
    assert parser.parse("extract text").intent == "extract_text"
    assert parser.parse("summarize visible content").intent == "screen_summary"


def test_parser_detects_region_ocr_payload() -> None:
    command = CommandParser().parse("extract text region 100 100 400 200")

    assert command.intent == "extract_text"
    assert command.payload == "region 100 100 400 200"


def test_parser_routes_stock_search_to_browser() -> None:
    command = CommandParser().parse("search Tesla stock")

    assert command.intent == "browser"
    assert command.payload == "google finance Tesla stock"


def test_parser_routes_financial_news_to_browser() -> None:
    command = CommandParser().parse("summarize financial news")

    assert command.intent == "browser"
    assert command.payload == "summarize financial news"


def test_parser_routes_chart_screenshot_to_browser() -> None:
    command = CommandParser().parse("capture chart screenshot for Tesla")

    assert command.intent == "browser"
    assert command.payload == "capture chart screenshot for Tesla"


def test_parser_routes_browser_slash_aliases() -> None:
    parser = CommandParser()

    assert parser.parse("/google-finance Tesla").payload == "google finance Tesla"
    assert parser.parse("/page-summary https://example.com").payload == "summarize https://example.com"
    assert parser.parse("/chart-screenshot Tesla").payload == "capture chart screenshot for Tesla"


def test_parser_routes_finance_analysis_commands() -> None:
    parser = CommandParser()

    assert parser.parse("analyze chart data/chart.png").payload == "chart data/chart.png"
    assert parser.parse("parse portfolio data/portfolio.txt").payload == "portfolio data/portfolio.txt"
    assert parser.parse("market summary data/prices.csv").payload == "summary data/prices.csv"
