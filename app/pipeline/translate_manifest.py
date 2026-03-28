from __future__ import annotations

from pathlib import Path

from app.config import AppConfig
from app.core.logging import get_logger, log_event
from app.core.manifest import load_manifest, save_manifest
from app.core.models import Manifest
from app.providers.translator.base import TranslatorProvider
from app.providers.translator.deepl_provider import DeepLTranslator
from app.providers.translator.huggingface_provider import HuggingFaceTranslator
from app.providers.translator.openai_provider import OpenAITranslator
from app.providers.translator.rule_based import RuleBasedTranslator

logger = get_logger("translate")


def get_translator(config: AppConfig) -> TranslatorProvider:
    provider = config.translator_provider.lower()
    if provider == "rule_based":
        return RuleBasedTranslator()
    if provider == "openai":
        return OpenAITranslator()
    if provider == "deepl":
        return DeepLTranslator()
    if provider in {"huggingface", "hf"}:
        return HuggingFaceTranslator(
            model_name=config.huggingface_model_name,
            device=config.huggingface_device,
        )
    raise ValueError(f"Unsupported translator provider: {config.translator_provider}")


def translate_manifest(manifest_path: Path, output_path: Path, config: AppConfig) -> Manifest:
    manifest = load_manifest(manifest_path)
    translator = get_translator(config)

    for region in manifest.regions:
        if not region.replace or region.translated_text.strip():
            continue
        region.translated_text = translator.translate(region.source_text, manifest.source_language, manifest.target_language)

    save_manifest(manifest, output_path)
    log_event(logger, "translate_complete", regions=len(manifest.regions), output=str(output_path))
    return manifest
