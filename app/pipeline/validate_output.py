from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from app.config import AppConfig
from app.core.image_io import load_image_cv, save_image_cv
from app.core.logging import get_logger, log_event
from app.core.manifest import load_manifest
from app.core.models import Manifest, ValidationReport
from app.core.utils import dump_json, ensure_dir
from app.pipeline.make_masks import build_manifest_mask

logger = get_logger("validate")


def validate_images(
    original: np.ndarray,
    edited: np.ndarray,
    manifest: Manifest,
    config: AppConfig,
    artifacts_dir: Path | None = None,
) -> ValidationReport:
    dimension_match = original.shape[:2] == edited.shape[:2]
    notes: list[str] = []
    if not dimension_match:
        notes.append("Edited image dimensions do not match the original.")
        return ValidationReport(
            status="FAIL",
            dimension_match=False,
            composition_match=False,
            bottom_preserved=False,
            outside_mask_changes_detected=True,
            changed_pixel_ratio_outside_masks=1.0,
            replaced_region_ids=[],
            unresolved_region_ids=[region.id for region in manifest.regions if region.replace],
            notes=notes,
        )

    combined_mask, _ = build_manifest_mask(original, manifest, config)
    allowed_kernel_radius = max(1, config.mask_padding_px + config.render.default_stroke_width)
    allowed_kernel = np.ones((allowed_kernel_radius * 2 + 1, allowed_kernel_radius * 2 + 1), dtype=np.uint8)
    allowed_mask = cv2.dilate(combined_mask, allowed_kernel, iterations=1)
    difference = cv2.absdiff(original, edited)
    diff_gray = cv2.cvtColor(difference, cv2.COLOR_BGR2GRAY) if difference.ndim == 3 else difference

    changed = (diff_gray > config.outside_mask_pixel_tolerance).astype(np.uint8) * 255
    outside_mask = cv2.bitwise_and(changed, cv2.bitwise_not(allowed_mask))
    outside_ratio = float(np.count_nonzero(outside_mask)) / float(outside_mask.size)
    outside_detected = outside_ratio > config.max_outside_mask_diff_ratio

    bottom_rows = max(1, int(original.shape[0] * config.validation.bottom_strip_ratio))
    bottom_change_ratio = float(np.count_nonzero(diff_gray[-bottom_rows:, :])) / float(diff_gray[-bottom_rows:, :].size)
    bottom_preserved = bottom_change_ratio == 0.0
    composition_match = dimension_match and bottom_preserved and not outside_detected

    replaced_ids: list[str] = []
    unresolved_ids: list[str] = []
    for region in manifest.regions:
        if not region.replace:
            continue
        x, y, w, h = region.bbox
        region_changed = np.count_nonzero(changed[y : y + h, x : x + w])
        if region_changed > 0:
            replaced_ids.append(region.id)
        else:
            unresolved_ids.append(region.id)

    if outside_detected:
        notes.append("Detected changes outside approved edit masks.")
    if not bottom_preserved:
        notes.append("Bottom of page appears modified or truncated.")
    if unresolved_ids:
        notes.append(f"Some replace=true regions were not visibly edited: {', '.join(unresolved_ids)}")

    if artifacts_dir and config.debug.save_diff_heatmap:
        ensure_dir(artifacts_dir)
        heatmap = cv2.applyColorMap(np.clip(diff_gray, 0, 255).astype(np.uint8), cv2.COLORMAP_JET)
        save_image_cv(artifacts_dir / "diff_heatmap.png", heatmap)
        save_image_cv(artifacts_dir / "outside_mask_changes.png", outside_mask)

    report = ValidationReport(
        status="PASS" if composition_match and not unresolved_ids else "FAIL",
        dimension_match=dimension_match,
        composition_match=composition_match,
        bottom_preserved=bottom_preserved,
        outside_mask_changes_detected=outside_detected,
        changed_pixel_ratio_outside_masks=outside_ratio,
        replaced_region_ids=replaced_ids,
        unresolved_region_ids=unresolved_ids,
        notes=notes,
    )
    log_event(logger, "validate_complete", status=report.status, outside_ratio=outside_ratio, unresolved=len(unresolved_ids))
    return report


def validate_paths(
    input_path: Path,
    edited_path: Path,
    manifest_path: Path,
    config: AppConfig,
    output_report_path: Path | None = None,
    artifacts_dir: Path | None = None,
) -> ValidationReport:
    original = load_image_cv(input_path)
    edited = load_image_cv(edited_path)
    manifest = load_manifest(manifest_path)
    report = validate_images(original, edited, manifest, config, artifacts_dir=artifacts_dir)
    if output_report_path:
        dump_json(output_report_path, report.model_dump(mode="json"))
    return report
