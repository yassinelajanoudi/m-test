from __future__ import annotations

import os

from app.providers.translator.base import TranslatorProvider


class OpenAITranslator(TranslatorProvider):
    def __init__(self, model: str = "gpt-4o-mini") -> None:
        try:
            from openai import OpenAI  # type: ignore
        except ImportError as exc:
            raise RuntimeError("openai package is not installed. Install comic-localizer[llm].") from exc
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY is not set.")
        self.client = OpenAI(api_key=api_key)
        self.model = model

    def translate(self, text: str, source_language: str, target_language: str) -> str:
        prompt = (
            "Translate the following comic dialogue from "
            f"{source_language} to {target_language}. Keep it concise, natural, and easy to fit in the same bubble. "
            "Preserve punctuation and emotional tone. Return only the translated text.\n\n"
            f"Text: {text}"
        )
        response = self.client.responses.create(model=self.model, input=prompt)
        return response.output_text.strip()
