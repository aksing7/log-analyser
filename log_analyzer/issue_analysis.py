"""Recurring-issue detection with emoji severity, per acceptance criteria:

'When user inputs a prompt to list top 3 issues, then no of times a issue
is occurred is greater than 5, greater than 3, greater than 2, use emojis
to indicate it.'
"""
from collections import Counter
from dataclasses import dataclass
from typing import List

from log_analyzer.config import (
    DEFAULT_SEVERITY_EMOJI,
    DEFAULT_SEVERITY_LABEL,
    SEVERITY_TIERS,
    TOP_ISSUES_DEFAULT_N,
)
from log_analyzer.log_parser import ParsedLog


@dataclass
class IssueSummary:
    template: str
    sample_message: str
    level: str
    count: int
    emoji: str
    severity: str


def severity_for_count(count: int):
    for threshold, emoji, label in SEVERITY_TIERS:
        if count > threshold:
            return emoji, label
    return DEFAULT_SEVERITY_EMOJI, DEFAULT_SEVERITY_LABEL


def top_issues(parsed: ParsedLog, top_n: int = TOP_ISSUES_DEFAULT_N) -> List[IssueSummary]:
    """Return the top-N recurring issues (non-INFO/DEBUG preferred) ranked by frequency."""
    candidates = [e for e in parsed.entries if e.level in ("CRITICAL", "ERROR", "WARNING")]
    if not candidates:
        candidates = parsed.entries

    counter = Counter(entry.template for entry in candidates)
    samples = {}
    levels = {}
    for entry in candidates:
        samples.setdefault(entry.template, entry.message)
        # Keep the most severe level observed for a given template.
        rank = {"CRITICAL": 3, "ERROR": 2, "WARNING": 1, "UNKNOWN": 0, "INFO": 0, "DEBUG": 0}
        if entry.template not in levels or rank.get(entry.level, 0) > rank.get(levels[entry.template], 0):
            levels[entry.template] = entry.level

    summaries = []
    for template, count in counter.most_common(top_n):
        emoji, severity = severity_for_count(count)
        summaries.append(
            IssueSummary(
                template=template,
                sample_message=samples[template],
                level=levels.get(template, "UNKNOWN"),
                count=count,
                emoji=emoji,
                severity=severity,
            )
        )
    return summaries


def format_top_issues_response(issues: List[IssueSummary]) -> str:
    if not issues:
        return "No recurring issues were found in the uploaded log."

    lines = ["Here are the top recurring issues:\n"]
    for rank, issue in enumerate(issues, start=1):
        lines.append(
            f"{rank}. {issue.emoji} **{issue.severity}** ({issue.count}x, {issue.level}) - "
            f"{issue.sample_message.strip()}"
        )
    return "\n".join(lines)
