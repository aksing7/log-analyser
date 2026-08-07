"""Parses raw .log content into structured entries and normalized templates.

Log formats vary widely across systems (see loghub datasets: Hadoop, HDFS,
Linux, Apache, etc.), so parsing is intentionally format-agnostic: every
line is treated as one entry, a severity level is sniffed from common
keywords, and a "template" is derived by replacing volatile tokens
(numbers, hex ids, uuids, ip addresses, timestamps, paths) with
placeholders. Lines that share a template are the same recurring issue
even though their concrete values differ.
"""
import re
from dataclasses import dataclass, field
from typing import List, Optional

_LEVEL_PATTERN = re.compile(
    r"\b(FATAL|CRITICAL|EXCEPTION|ERROR|SEVERE|FAIL(?:ED|URE)?|WARN(?:ING)?|INFO|DEBUG|TRACE|NOTICE)\b",
    re.IGNORECASE,
)

_TIMESTAMP_PATTERNS = [
    re.compile(r"^\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}(?:[.,]\d+)?"),
    re.compile(r"^\d{2}/\d{2}/\d{4} \d{2}:\d{2}:\d{2}"),
    re.compile(r"^[A-Za-z]{3}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2}"),
]

_NORMALIZERS = [
    (re.compile(r"\b[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}\b"), "<UUID>"),
    (re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"), "<IP>"),
    (re.compile(r"\b0x[0-9A-Fa-f]+\b"), "<HEX>"),
    (re.compile(r"\b\d+\.\d+\.\d+(?:\.\d+)?\b"), "<VERSION>"),
    (re.compile(r"(/[\w\-.]+){2,}"), "<PATH>"),
    (re.compile(r"\b\d+\b"), "<NUM>"),
]

_NORMALIZE_LEVEL_MAP = {
    "FATAL": "CRITICAL",
    "CRITICAL": "CRITICAL",
    "EXCEPTION": "ERROR",
    "ERROR": "ERROR",
    "SEVERE": "ERROR",
    "FAIL": "ERROR",
    "FAILED": "ERROR",
    "FAILURE": "ERROR",
    "WARN": "WARNING",
    "WARNING": "WARNING",
    "INFO": "INFO",
    "NOTICE": "INFO",
    "DEBUG": "DEBUG",
    "TRACE": "DEBUG",
}


@dataclass
class LogEntry:
    line_number: int
    raw: str
    level: str
    message: str
    template: str


@dataclass
class ParsedLog:
    entries: List[LogEntry] = field(default_factory=list)
    total_lines: int = 0

    @property
    def level_counts(self) -> dict:
        counts: dict = {}
        for entry in self.entries:
            counts[entry.level] = counts.get(entry.level, 0) + 1
        return counts


def _detect_level(line: str) -> str:
    match = _LEVEL_PATTERN.search(line)
    if not match:
        return "UNKNOWN"
    return _NORMALIZE_LEVEL_MAP.get(match.group(1).upper(), "UNKNOWN")


def _strip_timestamp(line: str) -> str:
    for pattern in _TIMESTAMP_PATTERNS:
        line = pattern.sub("", line, count=1)
    return line.strip()


def to_template(message: str) -> str:
    """Collapse volatile tokens so recurring issues share one signature."""
    template = message
    for pattern, placeholder in _NORMALIZERS:
        template = pattern.sub(placeholder, template)
    return re.sub(r"\s+", " ", template).strip().lower()


def parse_log(content: str) -> ParsedLog:
    lines = content.splitlines()
    entries: List[LogEntry] = []
    for idx, raw_line in enumerate(lines, start=1):
        if not raw_line.strip():
            continue
        level = _detect_level(raw_line)
        message = _strip_timestamp(raw_line)
        entries.append(
            LogEntry(
                line_number=idx,
                raw=raw_line,
                level=level,
                message=message,
                template=to_template(message),
            )
        )
    return ParsedLog(entries=entries, total_lines=len(lines))


def chunk_entries(parsed: ParsedLog, chunk_size: int, overlap: int) -> List[str]:
    """Group raw lines into overlapping text chunks for embedding/retrieval."""
    raw_lines = [entry.raw for entry in parsed.entries]
    if not raw_lines:
        return []
    step = max(chunk_size - overlap, 1)
    chunks = []
    for start in range(0, len(raw_lines), step):
        chunk = raw_lines[start : start + chunk_size]
        if chunk:
            chunks.append("\n".join(chunk))
        if start + chunk_size >= len(raw_lines):
            break
    return chunks
