from __future__ import annotations

from app.config import AppConfig
from app.core.image_io import load_image_cv
from app.core.manifest import load_manifest
from app.pipeline.render_text import render_page


def test_render_preserves_dimensions(synthetic_assets) -> None:
    config = AppConfig()
    image = load_image_cv(synthetic_assets["image"])
    manifest = load_manifest(synthetic_assets["manifest"])
    rendered, combined_mask, confidences = render_page(image, manifest, config)

    assert rendered.shape == image.shape
    assert combined_mask.shape == image.shape[:2]
    assert set(confidences) == {"r1", "r2"}
