# Layout pilot

| Detector | Raw or retained boxes | Matches at IoU ≥ 0.50 | Precision | Recall | ≥99% reference area covered |
|---|---:|---:|---:|---:|---:|
| mu | 11 | 10 | 90.9% | 90.9% | 8/11 |
| heron | 17 | 11 | 64.7% | 100.0% | 10/11 |
| filtered | 11 | 11 | 100.0% | 100.0% | 10/11 |

Padded full-width crop bands covered at least 99% of 11/11 reference rectangles.

## Local timing

* mu startup 0.26 s, first page 0.119 s, remaining four mean 0.310 s.
* heron startup 9.81 s, first page 0.565 s, remaining four mean 0.248 s.
