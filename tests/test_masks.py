from __future__ import annotations

from app.config import AppConfig
from app.core.image_io import load_image_cv
from app.core.manifest import load_manifest
from app.pipeline.make_masks import build_manifest_mask
from app.pipeline.restore_background import restore_regions


def test_mask_generation_and_restoration_locality(synthetic_assets) -> None:
    config = AppConfig()
    image = load_image_cv(synthetic_assets["image"])
    manifest = load_manifest(synthetic_assets["manifest"])
    combined, masks = build_manifest_mask(image, manifest, config)
    restored, _ = restore_regions(image, manifest, masks, config)

    assert combined.shape == image.shape[:2]
    assert combined.max() == 255
    assert set(masks) == {"r1", "r2"}

    changed = (restored != image).any(axis=2)
    outside_mask_changes = changed & (combined == 0)
    assert outside_mask_changes.sum() == 0
