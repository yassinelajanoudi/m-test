from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class StyleGuess(BaseModel):
    all_caps: bool = False
    bold: bool = False
    italic: bool = False
    outline: bool = False
    serif: bool = False
    comic_style: bool = True
    fill_color: str = "#000000"
    stroke_color: str = "#ffffff"
    stroke_width: int = 0


class TextRegion(BaseModel):
    id: str
    source_text: str = ""
    translated_text: str = ""
    language: str = "es"
    confidence: float = 0.0
    region_type: Literal["speech_bubble", "thought_bubble", "caption_box", "free_text"] = "speech_bubble"
    replace: bool = True
    bbox: list[int] = Field(default_factory=lambda: [0, 0, 0, 0], min_length=4, max_length=4)
    erase_polygon: list[list[int]] = Field(default_factory=list)
    placement_polygon: list[list[int]] = Field(default_factory=list)
    rotation_deg: float = 0.0
    text_direction: Literal["horizontal", "vertical"] = "horizontal"
    text_alignment_guess: Literal["left", "center", "right"] = "center"
    style_guess: StyleGuess = Field(default_factory=StyleGuess)
    background_hint: str = ""
    notes: str = ""

    @model_validator(mode="after")
    def polygons_default_to_bbox(self) -> "TextRegion":
        if not self.erase_polygon or not self.placement_polygon:
            x, y, w, h = self.bbox
            polygon = [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]
            if not self.erase_polygon:
                self.erase_polygon = polygon
            if not self.placement_polygon:
                self.placement_polygon = polygon
        return self


class Manifest(BaseModel):
    page_width: int
    page_height: int
    source_language: str = "es"
    target_language: str = "en"
    regions: list[TextRegion] = Field(default_factory=list)


class DetectRequest(BaseModel):
    input_path: Path
    output_manifest_path: Path | None = None
    config_path: Path | None = None


class TranslateRequest(BaseModel):
    manifest_path: Path
    output_manifest_path: Path | None = None
    config_path: Path | None = None


class RenderRequest(BaseModel):
    input_path: Path
    manifest_path: Path
    output_image_path: Path
    config_path: Path | None = None
    output_webp_path: Path | None = None


class ValidateRequest(BaseModel):
    input_path: Path
    edited_path: Path
    manifest_path: Path
    output_report_path: Path | None = None
    config_path: Path | None = None


class PipelineRequest(BaseModel):
    input_path: Path
    outdir: Path
    config_path: Path | None = None


class ValidationReport(BaseModel):
    status: Literal["PASS", "FAIL"]
    dimension_match: bool
    composition_match: bool
    bottom_preserved: bool
    outside_mask_changes_detected: bool
    changed_pixel_ratio_outside_masks: float
    replaced_region_ids: list[str]
    unresolved_region_ids: list[str]
    notes: list[str] = Field(default_factory=list)
