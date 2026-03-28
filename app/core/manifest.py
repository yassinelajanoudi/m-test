from __future__ import annotations

from pathlib import Path

from app.core.models import Manifest
from app.core.utils import dump_json, load_json


def save_manifest(manifest: Manifest, path: Path) -> None:
    dump_json(path, manifest.model_dump(mode="json"))


def load_manifest(path: Path) -> Manifest:
    return Manifest.model_validate(load_json(path))
