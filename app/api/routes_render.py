from __future__ import annotations

from fastapi import APIRouter

from app.config import load_config
from app.core.models import RenderRequest
from app.pipeline.render_text import render_to_path

router = APIRouter()


@router.post("/render")
def render_endpoint(request: RenderRequest) -> dict:
    config = load_config(request.config_path)
    image, _, confidences = render_to_path(
        request.input_path,
        request.manifest_path,
        request.output_image_path,
        config,
        artifacts_dir=request.output_image_path.parent / "artifacts",
        output_webp_path=request.output_webp_path,
    )
    return {
        "output_image_path": str(request.output_image_path),
        "output_webp_path": str(request.output_webp_path) if request.output_webp_path else None,
        "width": int(image.shape[1]),
        "height": int(image.shape[0]),
        "restoration_confidence": confidences,
    }
