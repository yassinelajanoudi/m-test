from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from app.config import AppConfig
from app.core.image_io import save_image_cv
from app.core.models import Manifest, TextRegion
from app.core.utils import ensure_dir


def restore_regions(
    image: np.ndarray,
    manifest: Manifest,
    masks: dict[str, np.ndarray],
    config: AppConfig,
    artifacts_dir: Path | None = None,
) -> tuple[np.ndarray, dict[str, float]]:
    restored = image.copy()
    confidences: dict[str, float] = {}
    previews_dir = ensure_dir(artifacts_dir / "restoration") if artifacts_dir and config.debug.save_restoration_previews else None

    for region in manifest.regions:
        if not region.replace or region.id not in masks:
            continue
        restored, confidence = restore_single_region(restored, region, masks[region.id], config)
        confidences[region.id] = confidence
        if previews_dir is not None:
            x, y, w, h = region.bbox
            save_image_cv(previews_dir / f"{region.id}.png", restored[y : y + h, x : x + w])
    return restored, confidences


def restore_single_region(image: np.ndarray, region: TextRegion, mask: np.ndarray, config: AppConfig) -> tuple[np.ndarray, float]:
    restored = image.copy()
    x, y, w, h = region.bbox
    crop = image[y : y + h, x : x + w]
    region_mask = mask[y : y + h, x : x + w]
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY) if crop.ndim == 3 else crop

    if region.background_hint in {"white_bubble", "light_caption"} and float(np.mean(gray)) >= config.restoration.white_fill_threshold:
        fill_value = int(np.median(gray[region_mask == 0])) if np.any(region_mask == 0) else 255
        filled = crop.copy()
        if filled.ndim == 2:
            filled[region_mask > 0] = fill_value
        else:
            filled[region_mask > 0] = [fill_value] * filled.shape[2]
        restored[y : y + h, x : x + w] = filled
        return restored, 0.95

    inpaint_flag = cv2.INPAINT_TELEA if config.restoration.mode.lower() == "telea" else cv2.INPAINT_NS
    restored = cv2.inpaint(restored, mask, config.restoration.radius, inpaint_flag)
    local_std = float(np.std(gray))
    confidence = max(0.35, min(0.9, 1.0 - (local_std / max(config.restoration.texture_std_threshold * 4.0, 1.0))))
    return restored, confidence
