from __future__ import annotations

from pathlib import Path

import numpy as np

from app.providers.ocr.base import OCRProvider, OCRWord


class PaddleOCRProvider(OCRProvider):
    def __init__(self, language: str = "es") -> None:
        try:
            from paddleocr import PaddleOCR  # type: ignore
        except ImportError as exc:
            raise RuntimeError("paddleocr is not installed. Install comic-localizer[ocr].") from exc
        self._ocr = PaddleOCR(use_angle_cls=False, lang=language)

    def detect(self, image: np.ndarray, image_path: Path | None = None) -> list[OCRWord]:
        result = self._ocr.ocr(image, cls=False)
        words: list[OCRWord] = []
        for line in result[0] if result else []:
            polygon, (text, confidence) = line
            normalized = [[int(round(x)), int(round(y))] for x, y in polygon]
            words.append(OCRWord(text=text, confidence=float(confidence), polygon=normalized))
        return words
