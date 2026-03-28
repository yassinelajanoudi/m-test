from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field


class RenderConfig(BaseModel):
    default_fill: str = "#111111"
    default_stroke: str = "#ffffff"
    default_stroke_width: int = 2
    min_font_size: int = 12
    max_font_size: int = 42
    polygon_inset_px: int = 6
    line_spacing: float = 1.15


class RestorationConfig(BaseModel):
    mode: str = "telea"
    radius: int = 3
    white_fill_threshold: int = 235
    texture_std_threshold: float = 12.0


class ValidationConfig(BaseModel):
    bottom_strip_ratio: float = 0.02
    heatmap_threshold: int = 10


class DebugConfig(BaseModel):
    save_overlays: bool = True
    save_masks: bool = True
    save_restoration_previews: bool = True
    save_diff_heatmap: bool = True


class AppConfig(BaseModel):
    ocr_provider: str = "dummy"
    translator_provider: str = "rule_based"
    allow_dummy_ocr_fallback: bool = False
    huggingface_model_name: str = "Helsinki-NLP/opus-mt-es-en"
    huggingface_device: int = -1
    source_language: str = "es"
    target_language: str = "en"
    mask_padding_px: int = 2
    mask_min_component_area: int = 8
    mask_refine_threshold: int = 210
    max_outside_mask_diff_ratio: float = 0.0005
    outside_mask_pixel_tolerance: int = 16
    font: dict[str, str] = Field(default_factory=dict)
    render: RenderConfig = Field(default_factory=RenderConfig)
    restoration: RestorationConfig = Field(default_factory=RestorationConfig)
    validation: ValidationConfig = Field(default_factory=ValidationConfig)
    debug: DebugConfig = Field(default_factory=DebugConfig)


def load_config(path: Path | None = None) -> AppConfig:
    default_path = Path("configs/default.yaml")
    config_path = path or default_path
    if not config_path.exists():
        return AppConfig()

    data: dict[str, Any] = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    return AppConfig.model_validate(data)
