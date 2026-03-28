from __future__ import annotations

import os

from app.providers.translator.base import TranslatorProvider


class DeepLTranslator(TranslatorProvider):
    def __init__(self) -> None:
        try:
            import deepl  # type: ignore
        except ImportError as exc:
            raise RuntimeError("deepl package is not installed. Install comic-localizer[deepl].") from exc
        api_key = os.getenv("DEEPL_API_KEY")
        if not api_key:
            raise RuntimeError("DEEPL_API_KEY is not set.")
        self.client = deepl.Translator(api_key)

    def translate(self, text: str, source_language: str, target_language: str) -> str:
        result = self.client.translate_text(text, source_lang=source_language.upper(), target_lang=target_language.upper())
        return result.text.strip()
