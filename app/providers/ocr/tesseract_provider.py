from __future__ import annotations

from pathlib import Path

import numpy as np

from app.providers.ocr.base import OCRProvider, OCRWord


class TesseractProvider(OCRProvider):
    def __init__(self, language: str = "spa") -> None:
        try:
            import pytesseract  # type: ignore
        except ImportError as exc:
            raise RuntimeError("pytesseract is not installed. Install comic-localizer[ocr].") from exc
        self._tesseract = pytesseract
        self.language = language

    def detect(self, image: np.ndarray, image_path: Path | None = None) -> list[OCRWord]:
        data = self._tesseract.image_to_data(image, lang=self.language, output_type=self._tesseract.Output.DICT)
        words: list[OCRWord] = []
        for i, text in enumerate(data["text"]):
            text = (text or "").strip()
            if not text:
                continue
            x, y, w, h = data["left"][i], data["top"][i], data["width"][i], data["height"][i]
            polygon = [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]
            confidence = max(0.0, float(data["conf"][i])) / 100.0
            words.append(OCRWord(text=text, confidence=confidence, polygon=polygon))
        return words
