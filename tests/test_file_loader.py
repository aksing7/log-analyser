import io

from docx import Document

from log_analyzer.file_loader import extract_text


def test_extract_text_from_log_bytes():
    raw = b"2024-01-01 10:00:00 ERROR something broke\n"
    assert extract_text("app.log", raw) == "2024-01-01 10:00:00 ERROR something broke\n"


def test_extract_text_from_txt_bytes():
    raw = "2024-01-01 10:00:00 WARNING disk almost full".encode("utf-8")
    assert extract_text("app.txt", raw) == "2024-01-01 10:00:00 WARNING disk almost full"


def _build_docx_bytes(lines):
    doc = Document()
    for line in lines:
        doc.add_paragraph(line)
    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


def test_extract_text_from_docx_paragraphs():
    raw = _build_docx_bytes([
        "2024-01-01 10:00:00 ERROR Connection refused to host 10.0.0.5",
        "2024-01-01 10:00:05 WARNING Disk usage at 91%",
    ])
    text = extract_text("app.docx", raw)
    lines = text.splitlines()
    assert lines == [
        "2024-01-01 10:00:00 ERROR Connection refused to host 10.0.0.5",
        "2024-01-01 10:00:05 WARNING Disk usage at 91%",
    ]


def test_extract_text_from_docx_skips_empty_paragraphs():
    raw = _build_docx_bytes(["First line", "", "Second line"])
    text = extract_text("app.docx", raw)
    assert text.splitlines() == ["First line", "Second line"]
