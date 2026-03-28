from __future__ import annotations

from pathlib import Path

from PIL import ImageDraw

from app.config import AppConfig
from app.core.image_io import cv_to_pil, pil_to_cv, save_image_cv
from app.core.logging import get_logger, log_event
from app.core.manifest import load_manifest
from app.core.models import Manifest
from app.core.utils import hex_to_rgb
from app.pipeline.layout_text import fit_text_to_region, load_font
from app.pipeline.make_masks import build_manifest_mask
from app.pipeline.restore_background import restore_regions

logger = get_logger("render")


def render_page(image, manifest: Manifest, config: AppConfig, artifacts_dir: Path | None = None):
    combined_mask, masks = build_manifest_mask(image, manifest, config, artifacts_dir=artifacts_dir)
    restored, confidences = restore_regions(image, manifest, masks, config, artifacts_dir=artifacts_dir)
    pil_image = cv_to_pil(restored)
    draw = ImageDraw.Draw(pil_image)

    for region in manifest.regions:
        if not region.replace:
            continue
        text = region.translated_text.strip() or region.source_text.strip()
        layout = fit_text_to_region(region, text, config)
        font = load_font(config, region, layout.font_size)
        fill = hex_to_rgb(region.style_guess.fill_color or config.render.default_fill)
        stroke_fill = hex_to_rgb(region.style_guess.stroke_color or config.render.default_stroke)
        stroke_width = region.style_guess.stroke_width or config.render.default_stroke_width
        x, y = layout.anchor_xy
        for line in layout.lines:
            draw.text((x, y), line, font=font, fill=fill, stroke_width=stroke_width, stroke_fill=stroke_fill)
            bbox = draw.textbbox((x, y), line, font=font, stroke_width=stroke_width)
            y = bbox[3] + max(1, int(getattr(font, "size", layout.font_size) * (config.render.line_spacing - 1)))

    return pil_to_cv(pil_image), combined_mask, confidences


def render_to_path(
    input_path: Path,
    manifest_path: Path,
    output_path: Path,
    config: AppConfig,
    artifacts_dir: Path | None = None,
    output_webp_path: Path | None = None,
):
    from app.core.image_io import load_image_cv

    image = load_image_cv(input_path)
    manifest = load_manifest(manifest_path)
    rendered, combined_mask, confidences = render_page(image, manifest, config, artifacts_dir=artifacts_dir)
    save_image_cv(output_path, rendered)
    if output_webp_path is not None:
        save_image_cv(output_webp_path, rendered)
    log_event(logger, "render_complete", output=str(output_path), confidence_summary=confidences)
    return rendered, combined_mask, confidences
