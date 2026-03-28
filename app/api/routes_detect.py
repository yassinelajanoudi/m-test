from __future__ import annotations

from fastapi import APIRouter

from app.config import load_config
from app.core.models import DetectRequest
from app.pipeline.detect_regions import detect_regions

router = APIRouter()


@router.post("/detect")
def detect_endpoint(request: DetectRequest) -> dict:
    config = load_config(request.config_path)
    output = request.output_manifest_path or request.input_path.with_suffix(".manifest.json")
    manifest = detect_regions(request.input_path, output, config, artifacts_dir=output.parent / "artifacts")
    return {"manifest_path": str(output), "manifest": manifest.model_dump(mode="json")}
