from python.utilities.check_environment import describe_platform, probe


def test_apple_silicon_flags_windows_tools():
    text = describe_platform("Darwin", "arm64")
    assert "Apple Silicon" in text and "SSIS" in text


def test_intel_mac_is_distinguished():
    assert describe_platform("Darwin", "x86_64").startswith("Intel Mac")


def test_missing_tool_returns_none():
    assert probe(["definitely-not-a-real-tool"]) is None


def test_failing_command_returns_none():
    assert probe(["python3", "-c", "raise SystemExit(1)"]) is None
