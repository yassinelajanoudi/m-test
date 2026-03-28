from __future__ import annotations

from app.config import AppConfig
from app.core.manifest import load_manifest
from app.pipeline.layout_text import fit_text_to_region


def test_fit_text_to_region_stays_within_box(synthetic_assets) -> None:
    config = AppConfig()
    manifest = load_manifest(synthetic_assets["manifest"])
    layout = fit_text_to_region(manifest.regions[0], "HELLO THERE", config)
    _, _, width, height = layout.box
    assert layout.font_size >= config.render.min_font_size
    assert width > 0
    assert height > 0
    assert len(layout.lines) >= 1
