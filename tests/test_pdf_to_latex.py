import pytest
from scripts.pdf_to_latex import convert_pdf_to_latex


def test_missing_file_returns_empty_string():
    # Non-existent PDF should return an empty string (graceful failure)
    out = convert_pdf_to_latex('/path/that/does/not/exist_hopefully_12345.pdf')
    assert isinstance(out, str)
    assert out == ''
