from __future__ import annotations

import argparse
from pathlib import Path

from fastapi import FastAPI

from app.api.routes_detect import router as detect_router
from app.api.routes_pipeline import router as pipeline_router
from app.api.routes_render import router as render_router
from app.api.routes_translate import router as translate_router
from app.api.routes_validate import router as validate_router
from app.config import load_config
from app.core.logging import configure_logging
from app.pipeline.detect_regions import detect_regions
from app.pipeline.render_text import render_to_path
from app.pipeline.run_pipeline import run_pipeline
from app.pipeline.translate_manifest import translate_manifest
from app.pipeline.validate_output import validate_paths

configure_logging()

app = FastAPI(title="Comic Localizer", version="0.1.0")
app.include_router(detect_router)
app.include_router(translate_router)
app.include_router(render_router)
app.include_router(validate_router)
app.include_router(pipeline_router)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="comic-localizer", description="Deterministic comic page localization tool.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    detect = subparsers.add_parser("detect")
    detect.add_argument("--input", type=Path, required=True)
    detect.add_argument("--output", type=Path, required=True)
    detect.add_argument("--config", type=Path, default=None)

    translate = subparsers.add_parser("translate")
    translate.add_argument("--manifest", type=Path, required=True)
    translate.add_argument("--output", type=Path, required=True)
    translate.add_argument("--config", type=Path, default=None)

    render = subparsers.add_parser("render")
    render.add_argument("--input", type=Path, required=True)
    render.add_argument("--manifest", type=Path, required=True)
    render.add_argument("--output", type=Path, required=True)
    render.add_argument("--webp-output", type=Path, default=None)
    render.add_argument("--config", type=Path, default=None)

    validate = subparsers.add_parser("validate")
    validate.add_argument("--input", type=Path, required=True)
    validate.add_argument("--edited", type=Path, required=True)
    validate.add_argument("--manifest", type=Path, required=True)
    validate.add_argument("--output", type=Path, required=True)
    validate.add_argument("--config", type=Path, default=None)

    pipeline = subparsers.add_parser("run-pipeline")
    pipeline.add_argument("--input", type=Path, required=True)
    pipeline.add_argument("--outdir", type=Path, required=True)
    pipeline.add_argument("--config", type=Path, default=None)
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    config = load_config(getattr(args, "config", None))

    if args.command == "detect":
        detect_regions(args.input, args.output, config, artifacts_dir=args.output.parent / "artifacts")
    elif args.command == "translate":
        translate_manifest(args.manifest, args.output, config)
    elif args.command == "render":
        render_to_path(args.input, args.manifest, args.output, config, artifacts_dir=args.output.parent / "artifacts", output_webp_path=args.webp_output)
    elif args.command == "validate":
        validate_paths(args.input, args.edited, args.manifest, config, output_report_path=args.output, artifacts_dir=args.output.parent / "artifacts")
    elif args.command == "run-pipeline":
        run_pipeline(args.input, args.outdir, config)
    else:
        parser.error(f"Unknown command: {args.command}")


if __name__ == "__main__":
    main()
