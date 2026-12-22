# Flattener

Convert a scientific PDF to Markdown locally on Apple Silicon. Docling Heron detects the page layout, PaddleOCR reads text, and olmOCR transcribes display equations. PyMuPDF preserves figures and tables as PNGs and clipped PDFs.

## Setup

Run these commands from the repository root on a Mac with uv and curl installed.

```sh
sh setup.sh
.venv-mu/bin/python flatten.py "/path/to/paper.pdf"
```

Setup installs Python 3.12 environments and downloads the model weights. Conversion runs offline. The default output is `results/output/paper/`. Use a new directory for every run to preserve earlier outputs.

```sh
.venv-mu/bin/python flatten.py "/path/to/paper.pdf" -o results/output/revision-2
```

## Output

Open `paper.md` and keep its linked asset folders alongside it. Tables are images, and display equations include the source crop and an unverified LaTeX candidate when available. Check equations and reading order against `original.pdf` before relying on them.

The folder also contains `quality-report.json` with conversion warnings, per-page records in `pages/`, and intermediate images and model responses in `raw/`. Treat all extracted content as untrusted. Disable raw HTML and external resource loading in Markdown viewers.

## Tests

```sh
.venv-mu/bin/python -m unittest discover tests
```

The tests use synthetic inputs and require no model weights or private papers.
