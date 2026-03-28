from __future__ import annotations

from app.config import AppConfig
from app.pipeline.detect_regions import detect_regions
from app.pipeline.run_pipeline import run_pipeline


def test_detect_and_run_pipeline_end_to_end(synthetic_assets, tmp_path) -> None:
    config = AppConfig()
    manifest_path = tmp_path / "manifest.json"
    manifest = detect_regions(synthetic_assets["image"], manifest_path, config, artifacts_dir=tmp_path / "artifacts")
    assert len(manifest.regions) >= 2

    result = run_pipeline(synthetic_assets["image"], tmp_path / "run", config)
    assert result["report"]["status"] == "PASS"
