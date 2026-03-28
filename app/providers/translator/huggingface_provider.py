from __future__ import annotations

from app.providers.translator.base import TranslatorProvider


class HuggingFaceTranslator(TranslatorProvider):
    """Local translation provider backed by a Hugging Face seq2seq model."""

    def __init__(self, model_name: str = "Helsinki-NLP/opus-mt-es-en", device: int = -1) -> None:
        try:
            from transformers import pipeline  # type: ignore
        except ImportError as exc:
            raise RuntimeError("transformers is not installed. Install comic-localizer[hf].") from exc

        self.model_name = model_name
        try:
            self._pipeline = pipeline("translation", model=model_name, tokenizer=model_name, device=device)
        except Exception as exc:  # pragma: no cover - depends on optional runtime deps
            raise RuntimeError(
                f"Failed to load Hugging Face translation model {model_name!r}. "
                "Make sure torch and sentencepiece are installed and the model can be downloaded."
            ) from exc

    def translate(self, text: str, source_language: str, target_language: str) -> str:
        result = self._pipeline(text, max_new_tokens=128)
        if not result:
            return text
        translated = result[0].get("translation_text", "").strip()
        return translated or text
