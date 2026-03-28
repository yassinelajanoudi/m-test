from __future__ import annotations

from fastapi import APIRouter

from app.config import load_config
from app.core.models import PipelineRequest
from app.pipeline.run_pipeline import run_pipeline

router = APIRouter()


@router.post("/run-pipeline")
def pipeline_endpoint(request: PipelineRequest) -> dict:
    config = load_config(request.config_path)
    return run_pipeline(request.input_path, request.outdir, config)
