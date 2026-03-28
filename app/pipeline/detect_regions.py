from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from app.config import AppConfig
from app.core.image_io import load_image_cv, save_image_cv
from app.core.logging import get_logger, log_event
from app.core.manifest import save_manifest
from app.core.models import Manifest, TextRegion
from app.core.utils import bbox_from_polygon, ensure_dir
from app.pipeline.classify_regions import classify_region
from app.providers.ocr.base import OCRProvider, OCRWord
from app.providers.ocr.easyocr_provider import EasyOCRProvider
from app.providers.ocr.paddleocr_provider import PaddleOCRProvider
from app.providers.ocr.tesseract_provider import TesseractProvider

logger = get_logger("detect")

SPANISH_HINTS = {
    "hola",
    "gracias",
    "adios",
    "adiós",
    "espera",
    "corre",
    "vamos",
    "sí",
    "si",
    "qué",
    "que",
    "por",
    "favor",
    "lo",
    "siento",
    "buenos",
    "días",
    "dias",
}


class DummyOCRProvider(OCRProvider):
    """Fallback deterministic OCR for tests and synthetic fixtures."""

    def __init__(self, allow_fallback: bool = False) -> None:
        self.allow_fallback = allow_fallback

    def detect(self, image: np.ndarray, image_path: Path | None = None) -> list[OCRWord]:
        if image_path and image_path.with_suffix(".ocr.json").exists():
            import json

            data = json.loads(image_path.with_suffix(".ocr.json").read_text(encoding="utf-8"))
            return [OCRWord(**item) for item in data]
        if not self.allow_fallback:
            raise RuntimeError(
                "Dummy OCR cannot be used on real pages. No sidecar OCR file was found, and no real OCR backend is configured. "
                "Install/configure EasyOCR, PaddleOCR, or pytesseract, then rerun detect."
            )
        return _synthetic_detection(image)


def get_ocr_provider(config: AppConfig) -> OCRProvider:
    provider = config.ocr_provider.lower()
    if provider == "dummy":
        return DummyOCRProvider(allow_fallback=config.allow_dummy_ocr_fallback)
    if provider == "easyocr":
        return EasyOCRProvider([config.source_language])
    if provider == "paddleocr":
        return PaddleOCRProvider(config.source_language)
    if provider == "tesseract":
        language = "spa" if config.source_language == "es" else config.source_language
        return TesseractProvider(language)
    raise ValueError(f"Unsupported OCR provider: {config.ocr_provider}")


def detect_regions(
    input_path: Path,
    output_manifest_path: Path,
    config: AppConfig,
    artifacts_dir: Path | None = None,
) -> Manifest:
    image = load_image_cv(input_path)
    provider = get_ocr_provider(config)
    words = provider.detect(image, input_path)
    manifest = build_manifest(image, words, config)
    save_manifest(manifest, output_manifest_path)

    if artifacts_dir and config.debug.save_overlays:
        ensure_dir(artifacts_dir)
        overlay = draw_ocr_overlay(image, manifest)
        save_image_cv(artifacts_dir / "ocr_overlay.png", overlay)

    log_event(logger, "detect_complete", regions=len(manifest.regions), input=str(input_path), output=str(output_manifest_path))
    return manifest


def build_manifest(image: np.ndarray, words: list[OCRWord], config: AppConfig) -> Manifest:
    height, width = image.shape[:2]
    regions: list[TextRegion] = []
    grouped = group_words(words)

    for idx, group in enumerate(grouped, start=1):
        polygon = _merge_polygons([word.polygon for word in group])
        x, y, w, h = bbox_from_polygon(polygon)
        crop = image[y : y + h, x : x + w]
        text = " ".join(word.text.strip() for word in group if word.text.strip())
        if not text:
            continue

        classification = classify_region(crop, text)
        language = "es" if looks_spanish(text) else "unknown"
        replace = classification.replace and language == config.source_language
        notes = classification.notes
        if language != config.source_language:
            replace = False
            notes = "; ".join(filter(None, [notes, "Language heuristic did not mark this as Spanish."]))

        regions.append(
            TextRegion(
                id=f"r{idx}",
                source_text=text,
                translated_text="",
                language=language,
                confidence=float(np.mean([word.confidence for word in group])),
                region_type=classification.region_type,  # type: ignore[arg-type]
                replace=replace,
                bbox=[x, y, w, h],
                erase_polygon=polygon,
                placement_polygon=polygon,
                text_alignment_guess=classification.alignment,  # type: ignore[arg-type]
                background_hint=classification.background_hint,
                notes=notes,
            )
        )

    return Manifest(
        page_width=width,
        page_height=height,
        source_language=config.source_language,
        target_language=config.target_language,
        regions=regions,
    )


def group_words(words: list[OCRWord]) -> list[list[OCRWord]]:
    if not words:
        return []
    sorted_words = sorted(words, key=lambda w: (min(p[1] for p in w.polygon), min(p[0] for p in w.polygon)))
    groups: list[list[OCRWord]] = []
    current: list[OCRWord] = []
    current_bbox: tuple[int, int, int, int] | None = None

    for word in sorted_words:
        bbox = bbox_from_polygon(word.polygon)
        if not current:
            current = [word]
            current_bbox = bbox
            continue
        if current_bbox and _should_merge(current_bbox, bbox):
            current.append(word)
            current_bbox = _union_bbox(current_bbox, bbox)
        else:
            groups.append(current)
            current = [word]
            current_bbox = bbox

    if current:
        groups.append(current)
    return groups


def looks_spanish(text: str) -> bool:
    lower = text.lower()
    return any(token in lower for token in SPANISH_HINTS) or any(ch in lower for ch in "áéíóúñ¿¡")


def draw_ocr_overlay(image: np.ndarray, manifest: Manifest) -> np.ndarray:
    overlay = image.copy()
    for region in manifest.regions:
        polygon = np.array(region.erase_polygon, dtype=np.int32)
        color = (0, 200, 0) if region.replace else (0, 0, 255)
        cv2.polylines(overlay, [polygon], isClosed=True, color=color, thickness=2)
        cv2.putText(overlay, region.id, (region.bbox[0], max(12, region.bbox[1] - 4)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1, cv2.LINE_AA)
    return overlay


def _should_merge(a: tuple[int, int, int, int], b: tuple[int, int, int, int]) -> bool:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    a_bottom = ay + ah
    b_bottom = by + bh
    vertical_gap = max(0, max(ay, by) - min(a_bottom, b_bottom))
    horizontal_gap = max(0, max(ax, bx) - min(ax + aw, bx + bw))
    line_height = max(ah, bh)
    return vertical_gap <= line_height * 0.6 and horizontal_gap <= max(30, min(aw, bw) * 1.2)


def _union_bbox(a: tuple[int, int, int, int], b: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    x0 = min(ax, bx)
    y0 = min(ay, by)
    x1 = max(ax + aw, bx + bw)
    y1 = max(ay + ah, by + bh)
    return x0, y0, x1 - x0, y1 - y0


def _merge_polygons(polygons: list[list[list[int]]]) -> list[list[int]]:
    points = np.array([point for polygon in polygons for point in polygon], dtype=np.int32)
    x, y, w, h = cv2.boundingRect(points)
    return [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]


def _synthetic_detection(image: np.ndarray) -> list[OCRWord]:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image
    _, inv = cv2.threshold(gray, 180, 255, cv2.THRESH_BINARY_INV)
    contours, _ = cv2.findContours(inv, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    words: list[OCRWord] = []
    for contour in contours:
        x, y, w, h = cv2.boundingRect(contour)
        area = w * h
        if area < 80 or area > gray.shape[0] * gray.shape[1] * 0.25:
            continue
        polygon = [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]
        words.append(OCRWord(text="hola", confidence=0.55, polygon=polygon))
    return sorted(words, key=lambda item: (item.polygon[0][1], item.polygon[0][0]))
