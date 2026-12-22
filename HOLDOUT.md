# Heron on ten additional papers

160 pages processed. Only PDF pages 3 and 4 of each paper are scored.

| Scope | References | Predictions | Matches | Precision | Recall | ≥95% area covered |
|---|---:|---:|---:|---:|---:|---:|
| All | 22 | 25 | 22 | 88.0% | 100.0% | 11 |
| picture | 16 | 19 | 16 | 84.2% | 100.0% | 11 |
| formula | 6 | 6 | 6 | 100.0% | 100.0% | 0 |
| 17429099 | 3 | 3 | 3 | 100.0% | 100.0% | 1 |
| 2587073 | 1 | 4 | 1 | 25.0% | 100.0% | 0 |
| 3009510 | 2 | 2 | 2 | 100.0% | 100.0% | 2 |
| 3018769 | 2 | 2 | 2 | 100.0% | 100.0% | 2 |
| 3024853 | 0 | 0 | 0 | — | — | 0 |
| 3028471 | 0 | 0 | 0 | — | — | 0 |
| 3364241 | 2 | 2 | 2 | 100.0% | 100.0% | 1 |
| 3366477 | 6 | 6 | 6 | 100.0% | 100.0% | 2 |
| 3391243 | 0 | 0 | 0 | — | — | 0 |
| 3740267 | 6 | 6 | 6 | 100.0% | 100.0% | 3 |

## Review flags

* 17429099-3 formula at 369, 764 px — IoU 0.82, coverage 82.7%
* 17429099-4 picture at 252, 312 px — IoU 0.93, coverage 93.1%
* 2587073-3 unmatched picture at 1, 7 px
* 2587073-3 unmatched picture at 817, 138 px
* 2587073-4 picture at 74, 120 px — IoU 0.78, coverage 77.7%
* 2587073-4 unmatched picture at 13, 9 px
* 3364241-4 picture at 93, 90 px — IoU 0.93, coverage 94.8%
* 3366477-3 picture at 508, 977 px — IoU 0.86, coverage 90.2%
* 3366477-4 formula at 521, 208 px — IoU 0.59, coverage 59.5%
* 3366477-4 formula at 521, 394 px — IoU 0.66, coverage 65.5%
* 3366477-4 picture at 81, 840 px — IoU 0.93, coverage 93.6%
* 3740267-4 formula at 226, 581 px — IoU 0.84, coverage 84.0%
* 3740267-4 formula at 641, 352 px — IoU 0.76, coverage 76.5%
* 3740267-4 formula at 671, 422 px — IoU 0.83, coverage 83.1%

## Performance and scope

41.3 seconds summed CPU detection time (0.26 s/page), excluding model startup and PDF rendering. Filtered candidate counts across 160 pages were 130 pictures and 52 formulas. These counts are unverified outside the 20-page sample.

Heron at 0.60 confidence, with the existing 95% containment filter. One reference per whole figure, excluding captions and decorative branding. Only standalone display formulas count. Approximate rectangles marked visually on 300 × 400 thumbnail canvases before inspecting predictions. Same-class matches assigned greedily by descending intersection over union (IoU), cutoff 0.50. Coverage measures the fraction of reference rectangle area inside its assigned prediction. Small formulas are sensitive to annotation precision. This is a single-reviewer layout check, not a measurement of OCR accuracy. Two first pages of these papers appeared in the prior text pilot. No pages of the layout development paper are included.
