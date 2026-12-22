# Flattener

[Full-paper reader](results/papers/index.html) · [Conversion report](LIBRARY.md) · [Text benchmark](PILOT.md) · [To-do list](TODO.md)

Local scientific prose benchmark on Apple Silicon. Open [the offline review](results/index.html) after building it. The left panel shows the original PDF page rendered by PDFium. Open PDF links to the untouched source. Page and converter controls switch the views together. Only sampled pages appear. Use Compare for another output and Raw Markdown to inspect syntax. Use the error menu, a 1 (unusable) to 5 (faithful) rating and notes for each page and engine. Export reviews before switching browsers or rebuilding. File URL storage is browser-dependent.

## Reproduce locally

Run from this directory. Requires uv, curl, Python 3.12, Java 11 as tested, Poppler 26.12.0 and an Apple Silicon Mac for MLX. Use a private directory if cloud sync is unwanted. This workspace is inside OneDrive. No inference service is used.

```sh
sh setup.sh
.venv-main/bin/python models.py paddle olmocr
.venv-main/bin/python benchmark.py --models all
.venv-main/bin/python dashboard.py
.venv-main/bin/python report.py
.venv-main/bin/python -m unittest discover tests
.venv-main/bin/python tests/ui.py
```

The UI smoke test requires Playwright Chromium (install with `.venv-main/bin/playwright install chromium` if absent). The dashboard itself needs only a browser. Setup syncs four environments from exact locks. Compare regenerated manifest hashes against the saved manifest before using new inputs. Model inventories pin Hugging Face commits and sizes. Downloads are the only network-dependent stage after setup.

```sh
.venv-main/bin/python benchmark.py
.venv-main/bin/python benchmark.py --models mu od --paper 3363571 --pages 2 3
.venv-main/bin/python benchmark.py --models paddle --force
.venv-main/bin/python dashboard.py
.venv-main/bin/python report.py
```

Default runs use three baseline workers on the pilot. Explicit paper selection defaults to page 1. Use --force for new timing runs. Per-page JSON in results/ENGINE contains raw md, configuration, timing and error details. A worker handles multiple pages. Cache checks include source hash, worker hash, environment lock and model metadata. Rebuild after changing references. A new checkout needs the private ground_truth directory for identical scores. Without it conversions remain reviewable. Never derive reference text from predictions.

## Protocol

* OSTI IDs, title, DOI when available, embedded title, SHA-256 and PDFium page counts are in manifest.json. The downloaded metadata is beside each local PDF. Page numbers are one-based PDF indices.
* Private UTF-8 ground_truth/ID-PAGE.txt contains the verified reference. order.json maps page keys to arrays of literal phrases. 3018769 p1 covers part of the abstract. 3740267 p1 crosses columns in the introduction. 3363571 p3 covers the entire body including headings and excluding running matter. Keep ordinary hyphens, use Unicode scripts and normalize whitespace. No scored display equations, figures or tables. Any raw math or markup from workers remains unverified.
* For partial pages Edlib finds the minimum character-edit substring, choosing the first tied location. This can clip boundary errors and undercount omissions. The complete body uses global alignment. NFC, entity decoding, simple emphasis/heading cleanup, numeric HTML scripts and whitespace folding precede Levenshtein scoring. WER uses whitespace tokens including punctuation. CER includes spaces. Pooled rates sum errors over reference lengths. Changes in spacing or LaTeX notation can count as errors. Deletion and insertion counts reflect alignment, not verified omissions or hallucinations.
* Order checks use first case-insensitive phrase offsets. Missing phrases fail adjacent pairs. Unit spacing can therefore reduce order scores. The separate continuity probe tests the specific column join. Review raw output to identify the underlying cause. Scored text is distinct from manual structural ratings.
* Cold is first successful request from process launch including imports and model initialization with OS caches uncontrolled. Repeat the first page immediately, then time one warm call per subsequent page. Java and Poppler launch subprocesses per request. Time excludes shared 1288-pixel raster preparation, scoring and UI. Direct MLX models receive rasters, baselines receive original PDFs. Different input paths reflect actual adapters. Peak RSS is sampled over each worker tree every 30 ms and can miss short processes or double count shared pages. MLX peak allocation overlaps RSS. Never add them. Projections multiply mean warm time by 1000 × 181/11 and exclude overhead. No production throughput claims.
* Keep source files and extracted material private. External links and raw HTML are disabled in rendered text. Keep parsers patched and isolate unknown inputs. This is process and dependency isolation, not a security sandbox.

## Plan

1. Validate corpus, inspect references, run the three-page pilot and inspect failures in the dashboard. See [research log](RESEARCH.md).
2. Review the scoring conventions before extending the verified set and repeating measurements across the corpus. Keep a held-out set.
3. After review, consider page-indexed blocks with source hash, page, bounds, type, confidence and original crop. Preserve an image for any uncertain equation. Require independent verification before accepting editable math. Future exporters could assemble paper.md, metadata.json, original.pdf, quality-report.json and separate figures, equations, tables and supplementary directories. No synthesis or ingestion is implemented.

## Equation and figure inspection

Use the five shortcuts above the paper selector. PDF pages 5, 6, 10, 14 and 17 of 3363571 compare the same full-page MLX adapters as the text pilot. Use page 14 for the indexed currents in equation 5.1 and page 17 for a graph failure. Raw Markdown shows unmodified model output. Local KaTeX previews are visual aids only. Notes are manual spot checks for the saved run, without equivalence verification. Neither adapter extracts figure assets. Original graphs remain visible on the PDF side. Review-only pages do not affect pilot metrics.

Install Node/npm for the local KaTeX dependency in setup.sh. Reproduce with these commands.

```sh
.venv-main/bin/python benchmark.py --models paddle olmocr --paper 3363571 --pages 5 6 10 14 17
.venv-main/bin/python benchmark.py --models paddle --paper 3363571 --pages 17 --max-tokens 5000
.venv-main/bin/python dashboard.py
.venv-main/bin/python tests/science_ui.py
```

## Hybrid region pilot

Run from the project root with the existing model downloads and locked environments.

```sh
.venv-main/bin/python hybrid.py
.venv-main/bin/python dashboard.py
.venv-main/bin/python tests/science_ui.py
```

Open results/index.html and choose a science shortcut. The hybrid pane includes source crops above unverified equations and PDF links for plots. Switch Compare between full-page PaddleOCR and olmOCR. The downloadable JSON records region bounds, model revisions, prompts and generation times. Results stay outside the text leaderboard. Page Markdown and relative assets live in results/hybrid. Keep the whole folder together.

The manual boundaries in hybrid.py use the 911 × 1288 preview coordinate system for this paper only. PyMuPDF clips page content into separate figure PDFs and renders 320 dpi previews. The PDF clips preserve original drawing commands and may retain other off-clip content. These files are not redacted. All other crops use 180 dpi, padded to at least 256 pixels high. PaddleOCR reads prose, inline notation, captions and the table region. olmOCR reads display math with a region-specific prompt. Cache keys include prompt, raster hash and model revision. Generation times exclude model load and region preparation. Do not compare them directly with whole-page benchmark times.

## Automatic layout pilot

[Layout results](LAYOUT.md) compare PyMuPDF Layout (mu), Docling Heron (heron) and Heron with nested panels removed (filtered). Select a science shortcut in the dashboard. Green dashes are the manual reference tightened to visible ink. Orange boxes are the selected detector or the actual padded crops. Changing the overlay changes the drawing only. Hybrid · Heron uses the filtered boxes, Hybrid · manual uses the original manual regions. The two full-page outputs remain selectable.

With the original corpus, science page previews and model installations available, run the following from the project root. The snapshot command only downloads model files and can be skipped when cached.

```sh
uv venv --python 3.12 .venv-layout
uv pip sync --python .venv-layout/bin/python layout.lock
.venv-layout/bin/python -c "from huggingface_hub import snapshot_download; snapshot_download('docling-project/docling-layout-heron',revision='8f39ad3c0b4c58e9c2d2c84a38465abf757272d8',allow_patterns=['*.json','*.safetensors'])"
.venv-mu/bin/python detect.py mu
HF_HUB_OFFLINE=1 .venv-layout/bin/python detect.py heron
.venv-main/bin/python score_layout.py
.venv-main/bin/python hybrid.py --auto
.venv-main/bin/python dashboard.py
.venv-main/bin/python tests/science_ui.py
```

The Apache-2.0 Heron checkpoint uses the model card threshold of 0.60. PyMuPDF Layout uses its bundled defaults. Results include raw labels, boxes, revisions and CPU timings in results/layout. Heron reads cached 911 × 1288 rasters. PyMuPDF reads PDF pages. Startup includes imports. The first page is separate from the mean of the other four. These are single local passes with different input preparation costs.

We evaluate nine displayed math regions and two whole figures, including numbers and panel labels. Reference rectangles are the bounds of pixels darker than 190 in each visually checked manual strip. Match predictions greedily by descending intersection over union (IoU) within class and page, one prediction per reference. IoU ≥ 0.50 is a match. Coverage is intersection area divided by reference area. It can expose partial crops even when IoU passes. It does not measure text accuracy or penalize excess area.

Heron returned three extra panel boxes per figure. The filter removes pictures with ≥95% of their area inside a larger retained picture. The routing trial pads vertically by seven pixels and uses the existing single-column body frame (x 106–805, y 115–1140). Remaining strips go to PaddleOCR. Blank white strips with empty responses are excluded from assembly. Raw responses remain on disk. This is an exploratory result on the same five pages used to develop the filter. It does not test column detection, general reading order or unseen papers.

## Heron validation on the ten remaining papers

[Open the local layout viewer](results/holdout/index.html) or read [the results](HOLDOUT.md). With the corpus, layout environment and Heron revision from the pilot installed, run the following from the project root.

```sh
.venv-main/bin/python render_holdout.py
HF_HUB_OFFLINE=1 .venv-layout/bin/python detect.py heron --holdout
.venv-main/bin/python holdout.py
.venv-main/bin/python dashboard.py
.venv-main/bin/python tests/holdout_ui.py
```

Use --force on the detector command to replace cached runs after changing settings. Review the 20 annotated pages using the Scored filter. Green dashed rectangles are approximate hand-marked extents from 300 × 400 thumbnail canvases, stored in holdout_refs.json. Single figures with multiple panels have one reference. Treat coverage as a diagnostic since loose boundaries and small equations make this sensitive to a few pixels. The other 140 pages are unscored. No fixed single-column cropping or additional OCR pass was used on this set.


## General library conversion

The library entry point accepts one or more local PDFs. No paper ID, page template or crop coordinates are required. Use the pinned model and environment setup above, including the cached Heron snapshot. Run the following from the workspace.

```sh
python3 convert.py
python3 convert.py "/path/to/new paper.pdf"
python3 convert.py --publish-only
```

The first command builds the library from the OSTI manifest, stanford.json and any private imports. The second registers local PDF copies by content hash, adds them to the library and runs the same pipeline. The third rebuilds the exports and dashboard from already prepared pages and OCR results. Inference runs offline. The script downloads missing Stanford source PDFs from the published proceedings and checks the recorded hashes. Local imports and all results stay ignored. The workspace is in OneDrive, so filesystem syncing may apply.

Use **Paper library** to pick a document. Click a region on the page image or a rendered block to find its counterpart. The review menu lists flagged pages in the current document. Orange outlines identify flagged regions. **Whole paper** and **Raw** together show the exported Markdown. Use **Paper + assets** to retain relative image links. The ZIP includes the source PDF, paper.md, clipped assets, metadata, quality notes and page coordinates. Rendered blocks can remain separate even where the exported Markdown joins a paragraph.

### Pipeline

1. Validate source hashes, rasterize at 1288 pixels on the long edge, and reuse matching local Heron detections. The 0.60 confidence and nested-picture filter are unchanged.
2. Estimate a gutter using vertically overlapping text on either side. Order each band from left to right, splitting at spanning elements. Group neighboring text, move detected notes to the end of each page, discard nested duplicate text, and suppress repeated short running margins. Titles, references and note boundaries use content and geometry rules. The older manually marked pilot and holdout references are isolated evaluation fixtures.
3. Use PaddleOCR for text regions and olmOCR for display crops. Use embedded text for detected list items and references when available. Preserve detected figures and tables as clipped PDFs and PNGs. PDF clips may include content outside their visible bounds. The scientific objects are not reconstructed or verified.
4. Compare OCR with the embedded text layer for conspicuous repetition, missing output and word disagreement. Use the text layer or original image for flagged failures. Recover embedded text in layout gaps and retain page images when gaps occur. Check sources directly for small labels, inline notation, citation order, nonstandard columns and missed regions. An unflagged page is not a guarantee of accuracy.

### Reproduction and tests

Run `.venv-main/bin/python papers.py --pilot` for the first page of each registered paper after layout detection. A complete run uses `python3 convert.py`. The engine caches crops by name, hash, prompt and model revision. The raw cache, layout boxes and standalone dashboard are in results/papers/raw, results/holdout and results/papers respectively. Both the page preview folder and local KaTeX installation are required by the dashboard. ZIP packages are independent of the dashboard.

```sh
.venv-main/bin/python -m unittest discover tests
.venv-main/bin/python tests/check_library.py
.venv-main/bin/python tests/library_ui.py
```

This remains a one- and two-column heuristic. Unusual layouts, rotations, three-column pages and scanned references require review. Error flags depend in part on the embedded text layer. The renderer disables external links and document HTML, but downloaded files should still be treated as untrusted.
