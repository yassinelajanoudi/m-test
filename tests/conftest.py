from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np
import pytest

from app.core.models import Manifest, TextRegion
from app.core.utils import dump_json


def create_synthetic_page(path: Path) -> None:
    width, height = 480, 640
    image = np.full((height, width, 3), 245, dtype=np.uint8)
    cv2.rectangle(image, (20, 20), (460, 620), (0, 0, 0), 3)
    cv2.rectangle(image, (40, 40), (440, 300), (255, 255, 255), -1)
    cv2.rectangle(image, (40, 40), (440, 300), (0, 0, 0), 2)
    cv2.rectangle(image, (60, 360), (420, 560), (230, 230, 230), -1)
    cv2.rectangle(image, (60, 360), (420, 560), (0, 0, 0), 2)
    cv2.putText(image, "HOLA", (145, 170), cv2.FONT_HERSHEY_SIMPLEX, 1.6, (0, 0, 0), 4, cv2.LINE_AA)
    cv2.putText(image, "GRACIAS", (115, 470), cv2.FONT_HERSHEY_SIMPLEX, 1.35, (20, 20, 20), 3, cv2.LINE_AA)
    ok, encoded = cv2.imencode(".png", image)
    if not ok:
        raise RuntimeError("Failed to encode synthetic page")
    path.write_bytes(encoded.tobytes())


def create_synthetic_ocr(path: Path) -> None:
    data = [
        {"text": "HOLA", "confidence": 0.99, "polygon": [[130, 130], [300, 130], [300, 185], [130, 185]]},
        {"text": "GRACIAS", "confidence": 0.98, "polygon": [[100, 430], [325, 430], [325, 485], [100, 485]]},
    ]
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def create_sample_manifest(path: Path) -> Manifest:
    manifest = Manifest(
        page_width=480,
        page_height=640,
        source_language="es",
        target_language="en",
        regions=[
            TextRegion(
                id="r1",
                source_text="HOLA",
                translated_text="HELLO",
                language="es",
                confidence=0.99,
                region_type="speech_bubble",
                replace=True,
                bbox=[130, 130, 170, 55],
                erase_polygon=[[130, 130], [300, 130], [300, 185], [130, 185]],
                placement_polygon=[[130, 130], [300, 130], [300, 185], [130, 185]],
                text_alignment_guess="center",
                background_hint="white_bubble",
            ),
            TextRegion(
                id="r2",
                source_text="GRACIAS",
                translated_text="THANKS",
                language="es",
                confidence=0.98,
                region_type="caption_box",
                replace=True,
                bbox=[100, 430, 225, 55],
                erase_polygon=[[100, 430], [325, 430], [325, 485], [100, 485]],
                placement_polygon=[[100, 430], [325, 430], [325, 485], [100, 485]],
                text_alignment_guess="center",
                background_hint="light_caption",
            ),
        ],
    )
    dump_json(path, manifest.model_dump(mode="json"))
    return manifest


@pytest.fixture()
def synthetic_assets(tmp_path: Path) -> dict[str, Path]:
    image_path = tmp_path / "synthetic_page.png"
    ocr_path = tmp_path / "synthetic_page.ocr.json"
    manifest_path = tmp_path / "sample_manifest.json"
    create_synthetic_page(image_path)
    create_synthetic_ocr(ocr_path)
    create_sample_manifest(manifest_path)
    return {"image": image_path, "ocr": ocr_path, "manifest": manifest_path}
