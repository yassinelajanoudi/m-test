from __future__ import annotations

import math
import textwrap
from dataclasses import dataclass

from PIL import Image, ImageDraw, ImageFont

from app.config import AppConfig
from app.core.models import TextRegion


@dataclass(slots=True)
class TextLayout:
    lines: list[str]
    font_size: int
    anchor_xy: tuple[int, int]
    box: tuple[int, int, int, int]


def fit_text_to_region(region: TextRegion, text: str, config: AppConfig) -> TextLayout:
    x_coords = [point[0] for point in region.placement_polygon]
    y_coords = [point[1] for point in region.placement_polygon]
    inset = config.render.polygon_inset_px
    x0 = min(x_coords) + inset
    y0 = min(y_coords) + inset
    x1 = max(x_coords) - inset
    y1 = max(y_coords) - inset
    width = max(20, x1 - x0)
    height = max(20, y1 - y0)

    best_layout: TextLayout | None = None
    for font_size in range(config.render.max_font_size, config.render.min_font_size - 1, -1):
        font = load_font(config, region, font_size)
        wrapped = wrap_text(text, font, width)
        bbox = measure_lines(wrapped, font, config.render.line_spacing)
        if bbox[2] <= width and bbox[3] <= height:
            anchor = compute_anchor(region.text_alignment_guess, x0, x1, y0, y1, bbox[2], bbox[3])
            best_layout = TextLayout(lines=wrapped, font_size=font_size, anchor_xy=anchor, box=(x0, y0, width, height))
            break

    if best_layout is None:
        font_size = config.render.min_font_size
        font = load_font(config, region, font_size)
        wrapped = wrap_text(text, font, width, force=True)
        bbox = measure_lines(wrapped, font, config.render.line_spacing)
        anchor = compute_anchor(region.text_alignment_guess, x0, x1, y0, y1, bbox[2], bbox[3])
        best_layout = TextLayout(lines=wrapped, font_size=font_size, anchor_xy=anchor, box=(x0, y0, width, height))
    return best_layout


def wrap_text(text: str, font: ImageFont.FreeTypeFont | ImageFont.ImageFont, max_width: int, force: bool = False) -> list[str]:
    normalized = " ".join(text.strip().split())
    words = normalized.split(" ") if normalized else [""]
    if not words:
        return [""]

    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}".strip()
        if text_width(candidate, font) <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
    lines.append(current)

    if not force:
        return lines

    forced: list[str] = []
    for line in lines:
        if text_width(line, font) <= max_width:
            forced.append(line)
            continue
        avg_chars = max(1, int(len(line) * (max_width / max(text_width(line, font), 1))))
        forced.extend(textwrap.wrap(line, width=max(1, avg_chars)))
    return forced


def measure_lines(lines: list[str], font: ImageFont.FreeTypeFont | ImageFont.ImageFont, line_spacing: float) -> tuple[int, int, int, int]:
    dummy = Image.new("RGB", (10, 10))
    draw = ImageDraw.Draw(dummy)
    widths = []
    heights = []
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font, stroke_width=0)
        widths.append(bbox[2] - bbox[0])
        heights.append(bbox[3] - bbox[1])
    width = max(widths) if widths else 0
    line_height = max(heights) if heights else getattr(font, "size", 12)
    height = math.ceil(len(lines) * line_height * line_spacing)
    return 0, 0, width, height


def compute_anchor(alignment: str, x0: int, x1: int, y0: int, y1: int, width: int, height: int) -> tuple[int, int]:
    if alignment == "left":
        x = x0
    elif alignment == "right":
        x = x1 - width
    else:
        x = x0 + max(0, (x1 - x0 - width) // 2)
    y = y0 + max(0, (y1 - y0 - height) // 2)
    return x, y


def load_font(config: AppConfig, region: TextRegion, font_size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    font_path = config.font.get(region.region_type, "")
    if font_path:
        try:
            return ImageFont.truetype(font_path, font_size)
        except OSError:
            pass
    try:
        return ImageFont.truetype("DejaVuSans.ttf", font_size)
    except OSError:
        return ImageFont.load_default()


def text_width(text: str, font: ImageFont.FreeTypeFont | ImageFont.ImageFont) -> int:
    dummy = Image.new("RGB", (10, 10))
    draw = ImageDraw.Draw(dummy)
    bbox = draw.textbbox((0, 0), text, font=font, stroke_width=0)
    return bbox[2] - bbox[0]
