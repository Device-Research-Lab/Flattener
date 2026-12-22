"""Write a shareable numeric summary, excluding raw predictions and references."""
from pathlib import Path
import json
from statistics import mean

pages = json.loads(Path("results/report.json").read_text())
pages = {k:v for k,v in pages.items() if "review" not in v}
names = {"mu": "PyMuPDF4LLM", "od": "OpenDataLoader", "poppler": "Poppler",
         "paddle": "PaddleOCR-VL 1.5 Q8", "olmocr": "olmOCR 2 Q4"}
quality, speed, detail = [], [], []
for k, name in names.items():
    runs = {key: p["runs"][k] for key, p in pages.items() if k in p["runs"]}
    if not runs:
        continue
    refs = []
    warm = []
    cold = []
    failed = []
    for key, r in runs.items():
        if "error" in r:
            failed.append(key)
            continue
        if r["warm"]:
            warm.append(r["warm"])
        if r["cold"]:
            cold.append(r["cold"])
        if s := r.get("score"):
            refs.append(s)
            detail.append(f"| {key} | {name} | {s['words']} | {s['we']/s['words']:.2%} | {s['ce']/s['chars']:.2%} | {s['order']}/{s['pairs']} | {s.get('continuity','—')} |")

    def total(metric):
        return sum(s[metric] for s in refs)

    if refs:
        wer = total('we') / total('words')
        cer = total('ce') / total('chars')
        quality.append((wer, f"| {name} | {len(refs)} | {total('words')} | {total('we')} | {wer:.2%} | {total('ce')} | {cer:.2%} | {total('order')}/{total('pairs')} |"))
    ram = max(r["peakRSS"] for r in runs.values())
    mlx = max(r.get("mlxMB",0) for r in runs.values())
    cfg = next(iter(runs.values()))["config"]
    size = sum(cfg.get("model",{}).get("files",{}).values())/1e6
    t = mean(warm) if warm else float('nan')
    c = mean(cold) if cold else float('nan')
    speed.append(f"| {name} | {len(warm)} | {c:.3f} | {t:.3f} | {60/t:.1f} | {ram:.1f} | {round(mlx) or '—'} | {round(size) or '—'} | {', '.join(failed) or 'None'} | {t*181000/39600:.2f} |")

lines = [
    "# Local pilot · Apple M5 Pro, 24 GiB",
    "",
    "## Quality",
    "",
    "Two partial passages and one full body page. Error counts include formatting differences. A single long page dominates the pooled rates. These results cannot establish a corpus-wide ranking.",
    "",
    "| Converter | n | Words | Word edits | WER | Char edits | CER | Order |",
    "|---|---:|---:|---:|---:|---:|---:|---:|",
    *[r for _,r in sorted(quality)],
    "",
    "| OSTI-page | Converter | Words | WER | CER | Order | Column join |",
    "|---|---|---:|---:|---:|---:|---|",
    *sorted(detail),
    "",
    "## Performance",
    "",
    "Only the last column is a time projection. Model sizes come from pinned file inventories. MLX and RSS overlap. A dash denotes unavailable or inapplicable measurements. PyMuPDF layout assets are bundled in the installed environment.",
    "",
    "| Converter | Warm n | Cold s | Warm s/page | Pages/min | Peak RSS MB | Peak MLX MB | Model MB | Failed pages | Estimated h/1k papers |",
    "|---|---:|---:|---:|---:|---:|---:|---:|---|---:|",
    *speed,
    "",
    "See [protocol](README.md), [research log](RESEARCH.md) and [local dashboard](results/index.html).",
]
Path("PILOT.md").write_text("\n".join(lines)+"\n")
