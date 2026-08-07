from log_analyzer.config import MAX_FILE_SIZE_BYTES
from log_analyzer.validators import validate_log_file


def test_valid_log_file_passes():
    result = validate_log_file("app.log", 1024)
    assert result.is_valid
    assert result.error_message == ""


def test_valid_docx_file_passes():
    result = validate_log_file("app.docx", 1024)
    assert result.is_valid


def test_valid_txt_file_passes():
    result = validate_log_file("app.txt", 1024)
    assert result.is_valid


def test_wrong_extension_is_rejected():
    result = validate_log_file("app.pdf", 1024)
    assert not result.is_valid
    assert "valid file format" in result.error_message.lower()


def test_oversized_file_is_rejected():
    result = validate_log_file("app.log", MAX_FILE_SIZE_BYTES + 1)
    assert not result.is_valid
    assert "maximum allowed size" in result.error_message.lower()


def test_empty_file_is_rejected():
    result = validate_log_file("app.log", 0)
    assert not result.is_valid


def test_extension_check_is_case_insensitive():
    result = validate_log_file("APP.LOG", 1024)
    assert result.is_valid
