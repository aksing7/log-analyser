"""Upload validation rules, mirroring the use-case acceptance criteria."""
from dataclasses import dataclass

from log_analyzer.config import ALLOWED_EXTENSIONS, MAX_FILE_SIZE_BYTES, MAX_FILE_SIZE_MB


@dataclass
class ValidationResult:
    is_valid: bool
    error_message: str = ""


def validate_log_file(filename: str, size_bytes: int) -> ValidationResult:
    """Validate an uploaded file against format and size rules.

    Scenario - Error Handling-1: wrong extension -> reject with a clear message.
    Scenario - Error Handling-2: file too large -> reject.
    """
    if not filename.lower().endswith(ALLOWED_EXTENSIONS):
        allowed = ", ".join(ALLOWED_EXTENSIONS[:-1]) + f", or {ALLOWED_EXTENSIONS[-1]}"
        return ValidationResult(
            is_valid=False,
            error_message=f"Upload only valid file format ({allowed} expected).",
        )

    if size_bytes > MAX_FILE_SIZE_BYTES:
        return ValidationResult(
            is_valid=False,
            error_message=(
                f"File exceeds the maximum allowed size of {MAX_FILE_SIZE_MB}MB."
            ),
        )

    if size_bytes == 0:
        return ValidationResult(
            is_valid=False,
            error_message="Uploaded file is empty.",
        )

    return ValidationResult(is_valid=True)
