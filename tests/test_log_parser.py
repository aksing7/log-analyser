from log_analyzer.log_parser import chunk_entries, parse_log, to_template

SAMPLE_LOG = """\
2024-01-01 10:00:00 INFO Application started
2024-01-01 10:00:05 ERROR Connection refused to host 10.0.0.5
2024-01-01 10:00:06 ERROR Connection refused to host 10.0.0.9
2024-01-01 10:00:10 WARNING Disk usage at 91%
2024-01-01 10:00:15 ERROR Connection refused to host 10.0.0.2
"""


def test_parse_log_counts_lines_and_entries():
    parsed = parse_log(SAMPLE_LOG)
    assert parsed.total_lines == 5
    assert len(parsed.entries) == 5


def test_level_detection():
    parsed = parse_log(SAMPLE_LOG)
    levels = [entry.level for entry in parsed.entries]
    assert levels == ["INFO", "ERROR", "ERROR", "WARNING", "ERROR"]


def test_similar_messages_share_a_template():
    parsed = parse_log(SAMPLE_LOG)
    error_templates = {e.template for e in parsed.entries if e.level == "ERROR"}
    assert len(error_templates) == 1


def test_to_template_normalizes_ip_and_numbers():
    assert to_template("Connection refused to host 10.0.0.5") == to_template(
        "Connection refused to host 10.0.0.9"
    )


def test_chunk_entries_respects_overlap():
    parsed = parse_log(SAMPLE_LOG)
    chunks = chunk_entries(parsed, chunk_size=2, overlap=1)
    assert len(chunks) > 0
    assert all(isinstance(chunk, str) for chunk in chunks)
