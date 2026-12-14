"""Read OCR words and group them into text lines."""

from dataclasses import dataclass, field

import numpy as np
import pytesseract


@dataclass
class Word:
    text: str
    confidence: float


@dataclass
class Line:
    text: str
    mean_confidence: float
    words: list[Word] = field(default_factory=list)


def read_lines(image: np.ndarray) -> list[Line]:
    """Return OCR lines grouped by block, paragraph and line numbers."""
    try:
        data = pytesseract.image_to_data(
            image, config="--psm 6", output_type=pytesseract.Output.DICT
        )
    except pytesseract.TesseractNotFoundError as error:
        raise ValueError(
            "Tesseract is not installed. Install tesseract-ocr before running OCR."
        ) from error
    groups: dict[tuple[int, int, int], list[Word]] = {}
    for index, text in enumerate(data["text"]):
        word = str(text).strip()
        if not word:
            continue
        key = (data["block_num"][index], data["par_num"][index], data["line_num"][index])
        groups.setdefault(key, []).append(Word(word, float(data["conf"][index])))
    lines = []
    for words in groups.values():
        confidence = sum(word.confidence for word in words) / len(words)
        lines.append(Line(" ".join(word.text for word in words), confidence, words))
    return lines
