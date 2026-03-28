from __future__ import annotations

from app.core.manifest import load_manifest


def test_manifest_schema_round_trip(synthetic_assets) -> None:
    manifest = load_manifest(synthetic_assets["manifest"])
    assert manifest.page_width == 480
    assert manifest.page_height == 640
    assert len(manifest.regions) == 2
    assert manifest.regions[0].translated_text == "HELLO"
    assert manifest.regions[1].replace is True
