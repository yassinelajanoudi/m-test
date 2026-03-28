from __future__ import annotations

from fastapi import APIRouter

from app.config import load_config
from app.core.models import TranslateRequest
from app.pipeline.translate_manifest import translate_manifest

router = APIRouter()


@router.post("/translate")
def translate_endpoint(request: TranslateRequest) -> dict:
    config = load_config(request.config_path)
    output = request.output_manifest_path or request.manifest_path.with_name(f"{request.manifest_path.stem}.translated.json")
    manifest = translate_manifest(request.manifest_path, output, config)
    return {"manifest_path": str(output), "manifest": manifest.model_dump(mode="json")}
