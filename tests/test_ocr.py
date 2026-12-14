"""Slow OCR test on a clean generated document."""

import pytest

from opspilot.ocr.preprocess import preprocess
from opspilot.ocr.reader import read_lines


@pytest.mark.slow
def test_ocr_reads_clean_image(clean_image):
    try:
        lines = read_lines(preprocess(str(clean_image)))
    except ValueError as error:
        if "Tesseract is not installed" in str(error):
            pytest.skip("Tesseract is not installed")
        raise
    text = " ".join(line.text for line in lines).upper()
    assert "ORD" in text
