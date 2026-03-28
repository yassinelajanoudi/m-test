from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from app.config import AppConfig
from app.core.image_io import save_image_cv
from app.core.models import Manifest, TextRegion
from app.core.utils import ensure_dir, polygon_to_np


def build_region_mask(image: np.ndarray, region: TextRegion, config: AppConfig) -> np.ndarray:
    height, width = image.shape[:2]
    polygon_mask = np.zeros((height, width), dtype=np.uint8)
    cv2.fillPoly(polygon_mask, [polygon_to_np(region.erase_polygon)], 255)

    x, y, w, h = region.bbox
    crop = image[y : y + h, x : x + w]
    crop_gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY) if crop.ndim == 3 else crop

    if region.background_hint in {"white_bubble", "light_caption"}:
        binary = cv2.threshold(crop_gray, config.mask_refine_threshold, 255, cv2.THRESH_BINARY_INV)[1]
    else:
        binary = cv2.adaptiveThreshold(crop_gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 15, 8)

    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(binary, connectivity=8)
    refined = np.zeros_like(binary)
    for label in range(1, num_labels):
        if stats[label, cv2.CC_STAT_AREA] >= config.mask_min_component_area:
            refined[labels == label] = 255

    kernel_size = max(1, int(config.mask_padding_px))
    kernel = np.ones((kernel_size * 2 + 1, kernel_size * 2 + 1), dtype=np.uint8)
    refined = cv2.dilate(refined, kernel, iterations=1)

    region_mask = np.zeros((height, width), dtype=np.uint8)
    region_mask[y : y + h, x : x + w] = refined
    return cv2.bitwise_and(region_mask, polygon_mask)


def build_manifest_mask(image: np.ndarray, manifest: Manifest, config: AppConfig, artifacts_dir: Path | None = None) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    masks: dict[str, np.ndarray] = {}
    combined = np.zeros(image.shape[:2], dtype=np.uint8)
    mask_dir = ensure_dir(artifacts_dir / "masks") if artifacts_dir and config.debug.save_masks else None

    for region in manifest.regions:
        if not region.replace:
            continue
        mask = build_region_mask(image, region, config)
        masks[region.id] = mask
        combined = cv2.bitwise_or(combined, mask)
        if mask_dir is not None:
            save_image_cv(mask_dir / f"{region.id}.png", mask)

    return combined, masks
