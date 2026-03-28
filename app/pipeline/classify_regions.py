from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass(slots=True)
class RegionClassification:
    region_type: str
    alignment: str
    background_hint: str
    replace: bool
    notes: str


def classify_region(crop: np.ndarray, text: str) -> RegionClassification:
    """Classify a text region using lightweight heuristics."""
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY) if crop.ndim == 3 else crop
    mean = float(np.mean(gray))
    std = float(np.std(gray))
    h, w = gray.shape[:2]
    aspect = w / max(h, 1)

    lower_text = text.lower().strip()
    if _looks_like_sound_effect(lower_text):
        return RegionClassification(
            region_type="free_text",
            alignment="center",
            background_hint="art_overlay",
            replace=False,
            notes="Likely sound effect or decorative text; excluded by heuristic.",
        )

    if mean > 220 and std < 25:
        region_type = "speech_bubble"
        background_hint = "white_bubble"
    elif mean > 190:
        region_type = "caption_box"
        background_hint = "light_caption"
    elif aspect < 0.6:
        region_type = "free_text"
        background_hint = "art_overlay"
    else:
        region_type = "caption_box"
        background_hint = "gradient_or_art"

    alignment = "center" if region_type in {"speech_bubble", "thought_bubble"} else "left"
    return RegionClassification(
        region_type=region_type,
        alignment=alignment,
        background_hint=background_hint,
        replace=True,
        notes="",
    )


def _looks_like_sound_effect(text: str) -> bool:
    if not text:
        return False
    compact = text.replace(" ", "")
    if len(compact) <= 5 and compact.isupper():
        return True
    repeated_chars = len(set(compact)) <= 2 and len(compact) >= 4
    return repeated_chars
