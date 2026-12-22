# Research log · 20 December 2026, local time

## Machine and selection

macOS 27.2.1, Apple M5 Pro (15 CPU and 16 GPU cores), Metal, 24 GiB unified RAM, no discrete VRAM. MLX reported a recommended GPU working set of 19.07 GB. At inspection about 6.0 GiB were inactive and 0.12 GiB free, with 149 GiB disk available. System Python 3.9.6, uv-managed 3.12.15 for this work. No nvcc or initial system MLX. Docker CLI 29.6.1 could not reach Colima, so use native processes. Java Corretto 11.0.32. HTTPS reached OSTI, PyPI, GitHub and Hugging Face outside the command sandbox. OSTI 3391243 needed one retry.

Use separate workers sequentially. Reserve roughly 4–6 GB for Paddle and 9–14 GB for olmOCR including activations, plus OS and apps. These are planning allowances. Actual model file bytes are in the pinned JSON inventories. The two downloads require about 6.8 GB together. A 7B BF16 model alone needs about 14 GB before activations. Avoid simultaneous loading. We selected contrasting model sizes with Apache-2.0 model cards and native MLX-VLM support. No upstream pipeline scores are inferred from these direct model calls.

## Release and licence survey

Package versions from PyPI stable metadata, GROBID from GitHub releases and Poppler from upstream on the inspection date. Model generations and package versions are separate. Only the five pilot adapters are implemented. Recheck exact weight terms before redistribution.

| Project | Finding and next action |
|---|---|
| [olmOCR](https://github.com/allenai/olmocr) 0.4.27 | Apache 2.0. Use [2-7B-1025 Q4](https://huggingface.co/mlx-community/olmOCR-2-7B-1025-4bit) with a local prose prompt. The upstream serving stack targets accelerators including CUDA. |
| [Chandra](https://github.com/datalab-to/chandra) 0.3.0 | Apache code, modified OpenRAIL-M weights. MLX Chandra Q4 is a candidate after checking its base revision and restrictions. Chandra 2 oQ8 needs separate memory testing. |
| [DeepSeek-OCR 2](https://github.com/deepseek-ai/DeepSeek-OCR-2) | No GitHub latest release returned. Apache repo licence. CUDA reference path unavailable. Test [MLX Q4](https://huggingface.co/mlx-community/DeepSeek-OCR-2-4bit) separately with documented image tiling. |
| [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) 3.8.0 | Apache 2.0. Pilot [VL 1.5 Q8](https://huggingface.co/mlx-community/PaddleOCR-VL-1.5-8bit) full-page OCR. The catalog also listed VL 1.8 BF16, a follow-up after processor compatibility checks. |
| [MinerU](https://github.com/opendatalab/MinerU) 4.4.6 | Custom MinerU Open Source License. MPS basic pipeline appears viable. Evaluate reading order and artefact removal after the pilot. |
| [Marker](https://github.com/datalab-to/marker) 2.2.1 | Apache code, modified Open Rail-M model terms. Consider native local execution with remote LLM features disabled. |
| [OpenDataLoader](https://github.com/opendataloader-project/opendataloader-pdf) 2.7.0 | Apache 2.0. Local Java conversion, no hybrid server. |
| [PyMuPDF4LLM](https://github.com/pymupdf/PyMuPDF4LLM) 2.3 | AGPL/commercial licensing. Default layout includes ONNX so the baseline is not purely heuristic. |
| [Poppler](https://poppler.freedesktop.org/) 26.12.0 | GPL family. Default pdftotext order, plain text control. |
| [GROBID](https://github.com/kermitt2/grobid) 0.9.1 | Apache 2.0. Deferred TEI baseline. Provision a separate compatible JDK following the release build or start a local Docker service after Colima is available. Define TEI-to-prose rules before comparison. |
| [Granite Docling 258M](https://huggingface.co/ibm-granite/granite-docling-258M) | Apache 2.0 compact alternative. Needs DocTags rendering and an independent timing run. |

## Evaluation decisions

[olmOCR-Bench](https://github.com/allenai/olmocr/tree/main/olmocr/bench) inspired ordered presence tests. [OmniDocBench](https://github.com/opendatalab/OmniDocBench) informed separation of prose edit errors from layout and other content. These are local tests, not official benchmark implementations. No published measurements enter the results.

Selected two-column device papers and a single-column body with a rotated margin stamp. Read PDFium rasterizations and transcribed before inspecting each page's predictions. No second human adjudication. After observing the footnote interruption we added a diagnostic continuity check. After finding a displaced block we scored the complete body page globally to capture extra text. Both decisions apply to all engines. Freeze these conventions before expansion.

Next sample should balance body pages, experimental and theoretical work, supplements, scans, citations, Greek letters, difficult hyphenation and complex layouts across all papers. Blind two reviewers to converter identity. Adjudicate references separately. Rate completeness, paragraph and heading structure, units/scripts, column transitions, marginalia, duplication, hallucination and Markdown usability. Review all disagreements against the original. Exclude non-prose regions using independent region labels. Do not infer accuracy on untested features.

## Pilot observations

All five workers returned nonempty text on all three pages. See [numerical report](PILOT.md). Paddle preserved the two excerpts and retained a printed page number on 3363571. Its plain headings need manual review. olmOCR emitted LaTeX section commands and used inline math for MoS₂, which differs from Unicode in the reference. PyMuPDF4LLM lost the hyphen in SPICE-level. OpenDataLoader frequently joined units to numbers. Poppler moved the bottom block ahead of the opening text, causing large global edit penalties. All three conventional adapters interrupted the column join on 3740267 with footnote text. Both MLX models passed that check. Assess prose fidelity and structural readability separately before choosing a pipeline.

## Hybrid inspection · 3363571

Five manually segmented pages yielded 15 PaddleOCR text regions, nine olmOCR display regions and two directly clipped figure PDFs. Both captions returned without the page 17 loop. All 12 panels were visible. All eight numbered formulas retained their labels. The page 14 indexed currents were preserved. Page 6 still confused Latin v with Greek nu. Page 14 contains faulty inline overbars and one malformed inline expression, shown as raw text. No mathematical equivalence checks were performed. The cropped run changed the input resolution and prompt as well as segmentation. Test automatic boundaries on held-out papers before drawing broader conclusions.

## Automatic layout trial · 21 December 2026

Compared PyMuPDF Layout and the locally cached Docling Heron checkpoint on the five science pages. See LAYOUT.md and README.md for the protocol. PyMuPDF captured 31% and 56% of the two reference plot areas. Heron's outer boxes covered over 99% of both. After nested-panel suppression and padding, all nine display transcriptions matched the manual run ignoring whitespace, including the wrong velocity symbol. Visually verified both clipped plot PDFs. Page 14 inline notation varied with boundaries. The next validation should freeze these rules before testing previously unseen papers and two-column layouts.

## Ten-paper Heron validation

The 0.60 detector threshold and 95% containment rule remained frozen. All 160 pages outside the layout development paper were processed. PDF pages 3 and 4 of each paper were visually marked before looking at predictions. All 22 scientific objects matched at IoU ≥0.50. Three decorative pictures on 2587073 were counted as false positives. See HOLDOUT.md for per-paper diagnostics. The low count of display equations and approximate margins limit conclusions on safe clipping. Keep Heron for candidate detection and verify crop edges independently before extending hybrid OCR to multi-column pages.

## Full papers · two-column pilot

Selected 3740267 (six pages, spanning figures and three equations) and 3018769 (five pages, two-column technical letter and dense references). Tested both opening pages and the equation page first. Added column-aware ordering, end-of-page note placement and a native bibliography path. Verified the introduction's cross-column join on 3740267 and the clipped figures visually. All 30 and 37 reference identifiers were present, respectively. This does not verify every reference field. A text-layer coverage check found only running headers and the report identifier outside selected regions. The latter is recorded in metadata. All three display crops are retained. On page 4, olmOCR transcribed the numerator of the third display incorrectly. This pilot does not establish automatic generalization or full-document WER.

## Library conversion · 21 December 2026

Replaced the full-paper pilot's hardcoded identifiers, cutoffs and caption assignments with the same planner for every input. Kept the original benchmark annotations and five-page manual pilot separate for repeatability. Registered 11 OSTI papers and two independent sources from Stanford's 50th Workshop on Geothermal Reservoir Engineering.

* [Scott et al., Enhancing Geothermal Reservoir Models with Discrete Magmatic Heat Sources](https://pangea.stanford.edu/ERE/pdf/IGAstandard/SGW/2025/Scott.pdf) · 14 pages
* [Aljubran et al., Enhanced Geothermal Systems for Reliable Decarbonization of the California Energy Grid](https://pangea.stanford.edu/ERE/pdf/IGAstandard/SGW/2025/Aljubran.pdf) · 10 pages

The first-page pilot exposed duplicate title assignment and merged author notes. Prioritize title and heading labels, use note markers and position, and remove redundant nested text boxes. The batch also exposed undetected material such as author affiliations and table labels. Preserve these separately from PDF text and flag the placement. Compare repeated phrases with the embedded text before flagging them, since author roles genuinely repeat.

The 205-page run is for review. It has no new full-paper ground truth. See LIBRARY.md for observed region and flag counts. Revisit crop padding, labels within multi-panel figures, inline notation and mixed-column order before using the Markdown for scientific decisions.
