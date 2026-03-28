from __future__ import annotations

from fastapi import APIRouter

from app.config import load_config
from app.core.models import ValidateRequest
from app.pipeline.validate_output import validate_paths

router = APIRouter()


@router.post("/validate")
def validate_endpoint(request: ValidateRequest) -> dict:
    config = load_config(request.config_path)
    report = validate_paths(
        request.input_path,
        request.edited_path,
        request.manifest_path,
        config,
        output_report_path=request.output_report_path,
        artifacts_dir=(request.output_report_path.parent / "artifacts") if request.output_report_path else request.edited_path.parent / "artifacts",
    )
    return report.model_dump(mode="json")
