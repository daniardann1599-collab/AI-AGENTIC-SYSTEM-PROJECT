from mac_ai_agent.automation.command_parser import AutomationCommandParser
from mac_ai_agent.automation.models import ScreenRegion


def test_parses_open_application() -> None:
    action = AutomationCommandParser().parse("open Safari")

    assert action.name == "open_application"
    assert action.args == ("Safari",)


def test_parses_click_position() -> None:
    action = AutomationCommandParser().parse("click 400 300")

    assert action.name == "click"
    assert action.args == (400, 300, "left")


def test_parses_region_screenshot() -> None:
    action = AutomationCommandParser().parse("screenshot region 10 20 300 200")

    assert action.name == "screenshot_region"
    assert action.args == (ScreenRegion(10, 20, 300, 200),)


def test_splits_basic_workflow() -> None:
    actions = AutomationCommandParser().parse_many("open Safari then search Google for Python")

    assert [action.name for action in actions] == ["open_application", "search_google"]


def test_parses_search_google_homepage() -> None:
    action = AutomationCommandParser().parse("search Google")

    assert action.name == "search_google"
    assert action.args == ("",)


def test_parses_switch_windows_before_app_switch() -> None:
    action = AutomationCommandParser().parse("switch windows")

    assert action.name == "switch_window"
    assert action.args == ()
