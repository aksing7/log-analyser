from log_analyzer.issue_analysis import format_top_issues_response, severity_for_count, top_issues
from log_analyzer.log_parser import parse_log


def _repeat_log(message: str, level: str, times: int) -> str:
    return "\n".join(f"2024-01-01 10:00:0{i%9} {level} {message}" for i in range(times))


def test_severity_tiers_match_acceptance_criteria():
    assert severity_for_count(6)[1] == "Critical"   # > 5
    assert severity_for_count(4)[1] == "High"        # > 3
    assert severity_for_count(3)[1] == "Moderate"     # > 2
    assert severity_for_count(2)[1] == "Low"          # <= 2


def test_top_issues_ranks_by_frequency():
    log_text = "\n".join(
        [
            _repeat_log("Disk full on node A", "ERROR", 6),
            _repeat_log("Timeout calling payment service", "ERROR", 4),
            _repeat_log("Cache miss for key", "WARNING", 3),
        ]
    )
    parsed = parse_log(log_text)
    issues = top_issues(parsed, top_n=3)

    assert len(issues) == 3
    assert issues[0].count == 6
    assert issues[0].emoji == "\U0001F534"
    assert issues[1].count == 4
    assert issues[1].emoji == "\U0001F7E0"
    assert issues[2].count == 3
    assert issues[2].emoji == "\U0001F7E1"


def test_format_top_issues_response_handles_empty():
    assert "No recurring issues" in format_top_issues_response([])
