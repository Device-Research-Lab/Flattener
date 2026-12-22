# Local pilot · Apple M5 Pro, 24 GiB

## Quality

Two partial passages and one full body page. Error counts include formatting differences. A single long page dominates the pooled rates. These results cannot establish a corpus-wide ranking.

| Converter | n | Words | Word edits | WER | Char edits | CER | Order |
|---|---:|---:|---:|---:|---:|---:|---:|
| PaddleOCR-VL 1.5 Q8 | 3 | 712 | 3 | 0.42% | 6 | 0.13% | 16/16 |
| olmOCR 2 Q4 | 3 | 712 | 8 | 1.12% | 34 | 0.71% | 16/16 |
| PyMuPDF4LLM | 3 | 712 | 11 | 1.54% | 22 | 0.46% | 16/16 |
| OpenDataLoader | 3 | 712 | 36 | 5.06% | 53 | 1.11% | 14/16 |
| Poppler | 3 | 712 | 408 | 57.30% | 2786 | 58.24% | 15/16 |

| OSTI-page | Converter | Words | WER | CER | Order | Column join |
|---|---|---:|---:|---:|---:|---|
| 3018769-1 | OpenDataLoader | 103 | 1.94% | 0.30% | 5/5 | — |
| 3018769-1 | PaddleOCR-VL 1.5 Q8 | 103 | 0.00% | 0.00% | 5/5 | — |
| 3018769-1 | Poppler | 103 | 1.94% | 0.30% | 5/5 | — |
| 3018769-1 | PyMuPDF4LLM | 103 | 1.94% | 0.15% | 5/5 | — |
| 3018769-1 | olmOCR 2 Q4 | 103 | 0.00% | 0.00% | 5/5 | — |
| 3363571-3 | OpenDataLoader | 518 | 5.98% | 1.09% | 4/6 | — |
| 3363571-3 | PaddleOCR-VL 1.5 Q8 | 518 | 0.58% | 0.17% | 6/6 | — |
| 3363571-3 | Poppler | 518 | 77.80% | 79.60% | 5/6 | — |
| 3363571-3 | PyMuPDF4LLM | 518 | 1.16% | 0.23% | 6/6 | — |
| 3363571-3 | olmOCR 2 Q4 | 518 | 1.16% | 0.75% | 6/6 | — |
| 3740267-1 | OpenDataLoader | 91 | 3.30% | 2.04% | 5/5 | fail |
| 3740267-1 | PaddleOCR-VL 1.5 Q8 | 91 | 0.00% | 0.00% | 5/5 | pass |
| 3740267-1 | Poppler | 91 | 3.30% | 2.04% | 5/5 | fail |
| 3740267-1 | PyMuPDF4LLM | 91 | 3.30% | 2.04% | 5/5 | fail |
| 3740267-1 | olmOCR 2 Q4 | 91 | 2.20% | 1.26% | 5/5 | pass |

## Performance

Only the last column is a time projection. Model sizes come from pinned file inventories. MLX and RSS overlap. A dash denotes unavailable or inapplicable measurements. PyMuPDF layout assets are bundled in the installed environment.

| Converter | Warm n | Cold s | Warm s/page | Pages/min | Peak RSS MB | Peak MLX MB | Model MB | Failed pages | Estimated h/1k papers |
|---|---:|---:|---:|---:|---:|---:|---:|---|---:|
| PyMuPDF4LLM | 3 | 0.496 | 0.195 | 307.8 | 467.5 | — | — | None | 0.89 |
| OpenDataLoader | 3 | 0.560 | 0.540 | 111.1 | 234.9 | — | — | None | 2.47 |
| Poppler | 3 | 0.045 | 0.023 | 2568.4 | 20.0 | — | — | None | 0.11 |
| PaddleOCR-VL 1.5 Q8 | 3 | 12.562 | 5.410 | 11.1 | 1533.4 | 2001 | 1100 | None | 24.73 |
| olmOCR 2 Q4 | 3 | 43.978 | 32.513 | 1.8 | 2484.8 | 6537 | 5653 | None | 148.61 |

See [protocol](README.md), [research log](RESEARCH.md) and [local dashboard](results/index.html).
