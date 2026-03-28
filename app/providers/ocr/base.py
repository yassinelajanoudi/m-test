from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import numpy as np


@dataclass(slots=True)
class OCRWord:
    text: str
    confidence: float
    polygon: list[list[int]]


class OCRProvider(Protocol):
    def detect(self, image: np.ndarray, image_path: Path | None = None) -> list[OCRWord]:
        """Return OCR words in image coordinates."""
