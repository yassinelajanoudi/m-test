from __future__ import annotations

import cv2

from app.config import AppConfig
from app.core.image_io import load_image_cv
from app.core.manifest import load_manifest
from app.pipeline.render_text import render_page
from app.pipeline.validate_output import validate_images


def test_validator_passes_on_localized_render(synthetic_assets) -> None:
    config = AppConfig()
    original = load_image_cv(synthetic_assets["image"])
    manifest = load_manifest(synthetic_assets["manifest"])
    rendered, _, _ = render_page(original, manifest, config)
    report = validate_images(original, rendered, manifest, config)

    assert report.dimension_match is True
    assert report.bottom_preserved is True
    assert report.status == "PASS"


def test_validator_fails_on_bottom_crop_like_change(synthetic_assets) -> None:
    config = AppConfig()
    original = load_image_cv(synthetic_assets["image"])
    manifest = load_manifest(synthetic_assets["manifest"])
    bad = original.copy()
    bad[-20:, :] = 255
    report = validate_images(original, bad, manifest, config)
    assert report.status == "FAIL"
    assert report.bottom_preserved is False


def test_validator_fails_on_outside_mask_changes(synthetic_assets) -> None:
    config = AppConfig()
    original = load_image_cv(synthetic_assets["image"])
    manifest = load_manifest(synthetic_assets["manifest"])
    bad = original.copy()
    cv2.circle(bad, (30, 610), 12, (255, 0, 0), -1)
    report = validate_images(original, bad, manifest, config)
    assert report.status == "FAIL"
    assert report.outside_mask_changes_detected is True
