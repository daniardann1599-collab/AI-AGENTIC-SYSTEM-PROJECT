from mac_ai_agent.core.security import SecurityDecisionType, SecurityManager


def test_blocks_forbidden_shell_like_command() -> None:
    decision = SecurityManager().validate_user_command("please run rm -rf /")

    assert decision.decision == SecurityDecisionType.BLOCK


def test_requires_confirmation_for_click() -> None:
    decision = SecurityManager().validate_user_command("click 400 300")

    assert decision.decision == SecurityDecisionType.CONFIRM
    assert decision.confirmation_id


def test_blocks_unlisted_application() -> None:
    decision = SecurityManager().validate_user_command("open Terminal")

    assert decision.decision == SecurityDecisionType.BLOCK


def test_allows_whitelisted_application() -> None:
    decision = SecurityManager().validate_user_command("open Safari")

    assert decision.decision == SecurityDecisionType.ALLOW


def test_safe_subprocess_rejects_unapproved_binary() -> None:
    try:
        SecurityManager().safe_subprocess_run(["python3", "-c", "print('no')"])
    except PermissionError:
        return
    raise AssertionError("Expected PermissionError")


def test_confirmation_parser() -> None:
    assert SecurityManager.parse_confirmation("confirm abcdef12-3456") == "abcdef12-3456"
