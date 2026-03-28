from __future__ import annotations

from pathlib import Path

import numpy as np

from app.providers.ocr.base import OCRProvider, OCRWord


class EasyOCRProvider(OCRProvider):
    def __init__(self, languages: list[str] | None = None) -> None:
        self.languages = languages or ["es"]
        try:
            import easyocr  # type: ignore
        except ImportError as exc:
            raise RuntimeError("easyocr is not installed. Install comic-localizer[ocr].") from exc
        self._reader = easyocr.Reader(self.languages, gpu=False)

    def detect(self, image: np.ndarray, image_path: Path | None = None) -> list[OCRWord]:
        result = self._reader.readtext(image)
        words: list[OCRWord] = []
        for polygon, text, confidence in result:
            normalized = [[int(round(x)), int(round(y))] for x, y in polygon]
            words.append(OCRWord(text=text, confidence=float(confidence), polygon=normalized))
        return words
