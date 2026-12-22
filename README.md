# Flattener

Convert a scientific PDF to Markdown locally on Apple Silicon, Windows x64, or Linux x86-64. Docling Heron detects the page layout, PaddleOCR reads text, and olmOCR transcribes display equations. PyMuPDF preserves figures and tables as PNGs and clipped PDFs.

## Setup

Install uv and curl, then run from the repository root. On Windows, use PowerShell with curl.exe available on PATH.

```sh
uv sync
uv run python flatten.py "/path/to/paper.pdf"
```

uv manages a single Python 3.12 environment in `.venv`. You can skip the explicit sync because `uv run` also installs dependencies. Layout detection and OCR run in separate processes using the same interpreter.

For example, in Windows PowerShell run

```powershell
uv run python flatten.py "C:\Papers\example.pdf"
```

### Hardware selection

| Platform | Default OCR runtime |
| --- | --- |
| Apple Silicon | MLX |
| Windows x64 and Linux x86-64 with a CUDA-capable PyTorch runtime | PyTorch on NVIDIA GPU |
| Windows x64 and Linux x86-64 without CUDA | PyTorch on CPU |

Heron runs on CPU. The OCR backend is printed at startup. Override it with `--backend cpu`, `--backend cuda`, or `--backend mlx`. The Windows and Linux builds include CUDA 13.2 libraries even on CPU machines. NVIDIA acceleration requires a compatible GPU and driver. Other GPUs use the CPU path.

The PyTorch equation model alone has about 16.6 GB of weights. Leave additional memory for inference. CPU processing can be slow. If GPU memory runs out, retry with `--backend cpu` and a fresh output directory.

### Model cache

Flattener downloads pinned model files from Hugging Face as needed. Heron handles layout, PaddleOCR is loaded for text, and olmOCR is loaded for display equations. Allow about 7 GB for MLX or 19 GB for PyTorch models, plus Python packages. Only model files are requested. PDFs and extracted content stay local.

The default cache is `results/models/`. Set `FLATTENER_MODELS` to use another directory. Complete files are reused, including existing PaddleOCR and olmOCR weights from earlier installations. After the required models and packages are cached, you can force offline operation.

```sh
HF_HUB_OFFLINE=1 uv run --offline python flatten.py "/path/to/paper.pdf" -o results/output/offline
```

In PowerShell, set `$env:HF_HUB_OFFLINE = "1"` before running `uv run --offline python flatten.py` with the PDF path. Remove the variable to allow model downloads again.

The default output is `results/output/paper/`. Use a new directory for every run to preserve earlier outputs.

```sh
uv run python flatten.py "/path/to/paper.pdf" -o results/output/revision-2
```

## Output

Open `paper.md` and keep its linked asset folders alongside it. Tables are images, and display equations include the source crop and an unverified LaTeX candidate when available. Check equations and reading order against `original.pdf` before relying on them.

The folder also contains `quality-report.json` with conversion warnings, per-page records in `pages/`, and intermediate images and model responses in `raw/`. Treat all extracted content as untrusted. Disable raw HTML and external resource loading in Markdown viewers.

## Project structure

The repository launcher `flatten.py` and `python -m flattener` both call the same CLI. For a new integration, call `flattener.pipeline.flatten(source, out, backend="auto")` with two `pathlib.Path` objects. It returns the path to the generated Markdown.

| Location | Responsibility |
| --- | --- |
| [cli.py](flattener/cli.py) | Command-line arguments and error messages |
| [pipeline.py](flattener/pipeline.py) | Conversion stages and offline worker processes |
| [layout/](flattener/layout/) | Heron detection, region geometry, columns and reading order |
| [pdf/](flattener/pdf/) | Crop source assets and recover embedded text between regions |
| [ocr/](flattener/ocr/) | Select hardware, load OCR engines and transcribe regions |
| [models/](flattener/models/) | Download and cache weights using pinned manifests |
| [markdown.py](flattener/markdown.py) | Assemble Markdown, links, fallbacks and quality warnings |
| [tests/](tests/) | Synthetic tests for the pipeline and individual components |

For example, a table transcription feature would reuse the existing PDF crops, add a reader under `ocr/`, and format its result in `markdown.py`. Keep downloaded weights and generated files under the ignored `results/` directory.

## Tests

```sh
uv run python -m unittest discover tests
```

The tests use synthetic inputs and require no model weights or private papers.
