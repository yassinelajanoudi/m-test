from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

import numpy as np


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def polygon_to_np(points: Iterable[Iterable[float]]) -> np.ndarray:
    return np.array([[int(round(x)), int(round(y))] for x, y in points], dtype=np.int32)


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    if len(value) != 6:
        raise ValueError(f"Expected 6-char hex color, got {value!r}")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def dump_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def bbox_from_polygon(points: Iterable[Iterable[float]]) -> tuple[int, int, int, int]:
    arr = np.array(list(points), dtype=np.int32)
    x, y, w, h = (
        int(arr[:, 0].min()),
        int(arr[:, 1].min()),
        int(arr[:, 0].max() - arr[:, 0].min()),
        int(arr[:, 1].max() - arr[:, 1].min()),
    )
    return x, y, w, h


def clamp_bbox(x: int, y: int, w: int, h: int, width: int, height: int) -> tuple[int, int, int, int]:
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(width, x + w)
    y1 = min(height, y + h)
    return x0, y0, max(0, x1 - x0), max(0, y1 - y0)
