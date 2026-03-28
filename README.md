# Comic Localizer

Comic Localizer is a deterministic comic/manga/manhwa page localization toolchain that replaces approved Spanish text with English while preserving the original page composition, dimensions, and artwork outside edited text regions.

## Why This Project Avoids Generative Redraw

This project does not use text-to-image, diffusion, or whole-page regeneration. Instead, it performs constrained in-place edits:

- detect text regions
- translate only approved regions
- generate tight erase masks
- restore local background pixels inside those masks
- render English text back into the same areas
- validate that the output dimensions and composition remain unchanged

That makes the system much safer for production localization workflows where panel layout, art, and page boundaries must stay intact.

## Features

- Deterministic single-page localization pipeline
- Pluggable OCR providers: `dummy`, `easyocr`, `paddleocr`, `tesseract`
- Pluggable translators: `rule_based`, `huggingface`, `openai`, `deepl`
- JSON manifest as the contract between stages
- FastAPI service
- Streamlit review UI
- Strict validation against unintended edits
- Debug artifact generation for overlays, masks, restoration previews, and diff heatmaps
- Synthetic test fixtures for CI-safe validation

## Project Tree

```text
comic_localizer/
  README.md
  pyproject.toml
  Dockerfile
  .env.example
  configs/
    default.yaml
  app/
    __init__.py
    main.py
    config.py
    api/
      __init__.py
      routes_detect.py
      routes_pipeline.py
      routes_render.py
      routes_translate.py
      routes_validate.py
    core/
      __init__.py
      image_io.py
      logging.py
      manifest.py
      models.py
      utils.py
    pipeline/
      __init__.py
      classify_regions.py
      detect_regions.py
      layout_text.py
      make_masks.py
      render_text.py
      restore_background.py
      run_pipeline.py
      translate_manifest.py
      validate_output.py
    providers/
      __init__.py
      ocr/
        __init__.py
        base.py
        easyocr_provider.py
        paddleocr_provider.py
        tesseract_provider.py
      translator/
        __init__.py
        base.py
        deepl_provider.py
        openai_provider.py
        rule_based.py
    ui/
      __init__.py
      review_app.py
  tests/
    fixtures/
      sample_manifest.json
      synthetic_page.png
    test_layout.py
    test_manifest.py
    test_masks.py
    test_render.py
    test_validate.py
```

## Setup

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e .[dev]
```

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e .[dev]
```

Optional extras:

```powershell
pip install -e .[dev,ocr]
pip install -e .[dev,hf]
```

## Install Tesseract

Tesseract has two required parts:

- the OCR engine itself
- the language data files, including Spanish `spa`

Official docs: Tesseract installation docs at `tesseract-ocr.github.io/tessdoc/Installation.html`

Windows:

1. Install Tesseract using the Windows installer referenced by the Tesseract project from UB Mannheim.
2. Make sure the install path is on `PATH`, usually `C:\Program Files\Tesseract-OCR`.
3. Verify the install:

```powershell
tesseract --version
tesseract --list-langs
```

4. Confirm `spa` appears in `--list-langs`. If it does not, install or copy the Spanish traineddata file into the `tessdata` folder.
5. Install the Python wrapper:

```powershell
pip install pytesseract
```

Linux:

```bash
sudo apt-get update
sudo apt-get install -y tesseract-ocr tesseract-ocr-spa
pip install pytesseract
```

macOS with Homebrew:

```bash
brew install tesseract
brew install tesseract-lang
pip install pytesseract
```

After that, switch OCR config:

```yaml
ocr_provider: "tesseract"
```

If you run:

```powershell
tesseract --list-langs
```

and only see `eng` and `osd`, Spanish OCR will not work yet.

## CLI

Detect text regions:

```bash
comic-localizer detect --input tests/fixtures/synthetic_page.png --output outputs/manifest.json
```

Translate a manifest:

```bash
comic-localizer translate --manifest outputs/manifest.json --output outputs/manifest.translated.json
```

Render an edited page:

```bash
comic-localizer render --input tests/fixtures/synthetic_page.png --manifest outputs/manifest.translated.json --output outputs/page.en.png
```

Validate an edited page:

```bash
comic-localizer validate --input tests/fixtures/synthetic_page.png --edited outputs/page.en.png --manifest outputs/manifest.translated.json --output outputs/report.json
```

Run the full pipeline:

```bash
comic-localizer run-pipeline --input tests/fixtures/synthetic_page.png --outdir outputs/run
```

## API

Run the FastAPI app:

```bash
uvicorn app.main:app --reload
```

Endpoints:

- `GET /health`
- `POST /detect`
- `POST /translate`
- `POST /render`
- `POST /validate`
- `POST /run-pipeline`

Example:

```bash
curl -X POST http://127.0.0.1:8000/run-pipeline \
  -H "Content-Type: application/json" \
  -d "{\"input_path\":\"tests/fixtures/synthetic_page.png\",\"outdir\":\"outputs/api-run\"}"
```

## Review UI

```bash
streamlit run app/ui/review_app.py
```

The MVP review app supports:

- image upload
- region inspection
- `replace` toggles
- source and translated text editing
- polygon coordinate editing in JSON
- restoration preview
- rendered preview
- validation report preview
- manifest export

## Validation Rules

Validation checks:

- exact width and height equality
- aspect ratio consistency
- preserved bottom edge
- rendered changes confined to approved edit zones plus a tiny tolerance
- manifest regions marked for replacement were actually edited

Validation fails loudly when page composition changes or outside-mask edits exceed tolerance.

## Provider Swapping

Set providers in `configs/default.yaml`:

```yaml
ocr_provider: dummy
translator_provider: rule_based
```

For a real local OCR + translation setup:

```yaml
ocr_provider: "tesseract"
translator_provider: "huggingface"
huggingface_model_name: "Helsinki-NLP/opus-mt-es-en"
huggingface_device: -1
```

## Hugging Face Translation

The project now supports a Hugging Face translation backend in [huggingface_provider.py](./app/providers/translator/huggingface_provider.py).

Install the optional translation stack:

```powershell
pip install -e .[hf]
```

Recommended default Spanish-to-English model for the MVP:

- `Helsinki-NLP/opus-mt-es-en`

That model is a practical fit for short bubble and caption text and is easy to swap later through config.

Example config:

```yaml
translator_provider: "huggingface"
huggingface_model_name: "Helsinki-NLP/opus-mt-es-en"
huggingface_device: -1
```

`huggingface_device` values:

- `-1` for CPU
- `0` for the first CUDA GPU

Notes:

- the first run downloads model weights from Hugging Face
- local translation quality depends on the chosen model
- long comic text should still be reviewed manually for fit and tone

Optional providers are abstracted behind interfaces. If a dependency is missing, the provider raises an actionable error and you can switch back to the default deterministic provider.

## Known Failure Cases

- Very stylized lettering can defeat OCR and mask refinement
- Complex text drawn over dense art may need manual review
- Vertical text is modeled but not fully typeset in the MVP
- Bubble tail avoidance is heuristic rather than semantic
- Automatic language detection uses lightweight heuristics, so mixed-language pages should be reviewed manually

## Extension Points

- add stronger OCR grouping or region classifiers
- add better gradient and halftone restoration modes
- add richer font/style extraction
- add batch processing and queue orchestration
- add human-in-the-loop web review tools with polygon drag editing
