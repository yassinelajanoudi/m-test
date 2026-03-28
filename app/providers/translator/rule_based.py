from __future__ import annotations

import re

from app.providers.translator.base import TranslatorProvider


class RuleBasedTranslator(TranslatorProvider):
    """Tiny deterministic translator for tests and offline demos."""

    def __init__(self) -> None:
        self.dictionary = {
            "hola": "hello",
            "mundo": "world",
            "gracias": "thanks",
            "si": "yes",
            "sí": "yes",
            "no": "no",
            "vamos": "let's go",
            "corre": "run",
            "espera": "wait",
            "te veo": "see you",
            "cuidado": "watch out",
            "buenos dias": "good morning",
            "buenos días": "good morning",
            "que": "what",
            "qué": "what",
            "quien": "who",
            "quién": "who",
            "por favor": "please",
            "lo siento": "sorry",
            "adios": "bye",
            "adiós": "bye",
        }

    def translate(self, text: str, source_language: str, target_language: str) -> str:
        normalized = re.sub(r"\s+", " ", text.strip().lower())
        if normalized in self.dictionary:
            return self._preserve_caps(text, self.dictionary[normalized])

        words = normalized.split(" ")
        translated = [self.dictionary.get(word, word) for word in words]
        combined = " ".join(translated)
        return self._preserve_caps(text, combined)

    @staticmethod
    def _preserve_caps(source: str, translated: str) -> str:
        stripped = source.strip()
        if stripped.isupper():
            return translated.upper()
        if stripped[:1].isupper():
            return translated.capitalize()
        return translated
