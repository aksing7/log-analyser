"""Extracts plain text from an uploaded file, regardless of format.

.log files are decoded directly. .docx files are read with python-docx and
flattened to one line per paragraph (plus table cell text, if any), so the
rest of the pipeline (parse_log, chunking, embeddings) can treat both
formats identically from this point on.
"""
import io


def extract_text(filename: str, raw_bytes: bytes) -> str:
    if filename.lower().endswith(".docx"):
        return _extract_docx_text(raw_bytes)
    return raw_bytes.decode("utf-8", errors="replace")


def _extract_docx_text(raw_bytes: bytes) -> str:
    from docx import Document

    document = Document(io.BytesIO(raw_bytes))
    lines = [p.text for p in document.paragraphs if p.text.strip()]

    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                lines.append("  ".join(cells))

    return "\n".join(lines)
