from __future__ import annotations

from pathlib import Path

from app.config import AppConfig
from app.core.logging import get_logger, log_event
from app.core.utils import ensure_dir
from app.pipeline.detect_regions import detect_regions
from app.pipeline.render_text import render_to_path
from app.pipeline.translate_manifest import translate_manifest
from app.pipeline.validate_output import validate_paths

logger = get_logger("pipeline")


def run_pipeline(input_path: Path, outdir: Path, config: AppConfig) -> dict:
    outdir = ensure_dir(outdir)
    artifacts_dir = ensure_dir(outdir / "artifacts")
    manifest_path = outdir / "manifest.json"
    translated_manifest_path = outdir / "manifest.translated.json"
    rendered_path = outdir / "page.en.png"
    rendered_webp_path = outdir / "page.en.webp"
    report_path = outdir / "report.json"

    detect_regions(input_path, manifest_path, config, artifacts_dir=artifacts_dir)
    translate_manifest(manifest_path, translated_manifest_path, config)
    render_to_path(input_path, translated_manifest_path, rendered_path, config, artifacts_dir=artifacts_dir, output_webp_path=rendered_webp_path)
    report = validate_paths(input_path, rendered_path, translated_manifest_path, config, output_report_path=report_path, artifacts_dir=artifacts_dir)
    if report.status != "PASS":
        log_event(logger, "pipeline_failed", report=report.model_dump(mode="json"))
        raise RuntimeError(f"Validation failed: {report.notes}")

    payload = {
        "manifest_path": str(manifest_path),
        "translated_manifest_path": str(translated_manifest_path),
        "rendered_path": str(rendered_path),
        "rendered_webp_path": str(rendered_webp_path),
        "report_path": str(report_path),
        "report": report.model_dump(mode="json"),
    }
    log_event(logger, "pipeline_complete", outdir=str(outdir))
    return payload
