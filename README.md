# Flattener

Convert a scientific PDF to Markdown locally on Apple Silicon. Docling Heron detects the page layout, PaddleOCR reads text, and olmOCR transcribes display equations. PyMuPDF preserves figures and tables as PNGs and clipped PDFs.

## Setup

On an Apple Silicon Mac with uv and curl installed, run from the repository root.

```sh
uv sync
uv run python flatten.py "/path/to/paper.pdf"
```

uv manages a single Python 3.12 environment in `.venv`. You can skip the explicit sync because `uv run` also installs dependencies. Layout detection and OCR run in separate processes using the same interpreter.

### Model cache

Flattener downloads pinned model files from Hugging Face as needed. Heron handles layout, PaddleOCR is loaded for text, and olmOCR is loaded for display equations. Allow about 7 GB for all three models. Only model files are requested. PDFs and extracted content stay local.

The default cache is `results/models/`. Set `FLATTENER_MODELS` to use another directory. Complete files are reused, including existing PaddleOCR and olmOCR weights from earlier installations. After the required models and packages are cached, you can force offline operation.

```sh
HF_HUB_OFFLINE=1 uv run --offline python flatten.py "/path/to/paper.pdf" -o results/output/offline
```

The default output is `results/output/paper/`. Use a new directory for every run to preserve earlier outputs.

```sh
uv run python flatten.py "/path/to/paper.pdf" -o results/output/revision-2
```

## Output

Open `paper.md` and keep its linked asset folders alongside it. Tables are images, and display equations include the source crop and an unverified LaTeX candidate when available. Check equations and reading order against `original.pdf` before relying on them.

The folder also contains `quality-report.json` with conversion warnings, per-page records in `pages/`, and intermediate images and model responses in `raw/`. Treat all extracted content as untrusted. Disable raw HTML and external resource loading in Markdown viewers.

## Tests

```sh
uv run python -m unittest discover tests
```

The tests use synthetic inputs and require no model weights or private papers.
