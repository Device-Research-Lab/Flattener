"""Build the offline Heron review and report from frozen annotations."""
from pathlib import Path
import json,html
from collections import Counter
from routing import area,overlap
root=Path('results/holdout')
truth=json.loads(Path('holdout_refs.json').read_text())
manifest=json.loads(Path('manifest.json').read_text())
data={}
def compare(refs,boxes):
    pairs=[]
    for i,r in enumerate(refs):
        for j,d in enumerate(boxes):
            if r['label']!=d['label']:continue
            a,b=r['box'],d['box']
            common=overlap(a,b)
            pairs.append((common/(area(a)+area(b)-common),i,j,common/area(a)))
    used=set()
    for iou,i,j,coverage in sorted(pairs,reverse=True):
        if not iou or j in used or 'iou' in refs[i]:continue
        refs[i].update(iou=iou,coverage=coverage)
        used.add(j)
        boxes[j]['iou']=iou

for paper,m in manifest.items():
    if paper=='3363571': continue
    r=json.loads((root/(paper+'.json')).read_text())
    assert r['source']==m['sha256'] and len(r['pages'])==m['pages']
    for n,page in r['pages'].items():
        key=paper+'-'+n
        w,h=page['size']
        scale=min(300/w,400/h)
        refs=[dict(label=t,box=[x/scale,y/scale,u/scale,v/scale]) for t,x,y,u,v in truth.get(key,[])]
        if key in truth: compare(refs,page['filtered'])
        data[key]=dict(title=html.unescape(m['title']),refs=refs,scored=key in truth,**page)
assert len(data)==160 and set(truth)<=data.keys()
def summary(pages,label=None):
    rr=[x for v in pages if v['scored'] for x in v['refs'] if not label or x['label']==label]
    pp=[x for v in pages if v['scored'] for x in v['filtered'] if not label or x['label']==label]
    hit=sum(x.get('iou',0)>=.5 for x in rr)
    return [len(rr),len(pp),hit,*[f'{hit/d:.1%}' if d else '—' for d in [len(pp),len(rr)]],sum(x.get('coverage',0)>=.95 for x in rr)]
rows=[['All',*summary(data.values())],*[ [t,*summary(data.values(),t)] for t in ['picture','formula']]]
for paper in manifest:
    pages=[p for k,p in data.items() if k.startswith(paper+'-')]
    if pages:rows.append([paper,*summary(pages)])
lines=['# Heron on ten additional papers','','160 pages processed. Only PDF pages 3 and 4 of each paper are scored.','',
'| Scope | References | Predictions | Matches | Precision | Recall | ≥95% area covered |','|---|---:|---:|---:|---:|---:|---:|']
for row in rows: lines.append('| '+' | '.join(map(str,row))+' |')
lines+=['','## Review flags','']
for k,p in data.items():
    if not p['scored']:continue
    for x in p['refs']:
        if x.get('coverage',0)<.95 or x.get('iou',0)<.5:
            lines.append(f"* {k} {x['label']} at {round(x['box'][0])}, {round(x['box'][1])} px — IoU {x.get('iou',0):.2f}, coverage {x.get('coverage',0):.1%}")
    for x in p['filtered']:
        if x.get('iou',0)<.5:lines.append(f"* {k} unmatched {x['label']} at {round(x['box'][0])}, {round(x['box'][1])} px")
count=Counter(x['label'] for p in data.values() for x in p['filtered'])
seconds=sum(p['seconds'] for p in data.values())
lines+=['','## Performance and scope','',f'{seconds:.1f} seconds summed CPU detection time ({seconds/len(data):.2f} s/page), excluding model startup and PDF rendering. Filtered candidate counts across 160 pages were {count["picture"]} pictures and {count["formula"]} formulas. These counts are unverified outside the 20-page sample.','',
'Heron at 0.60 confidence, with the existing 95% containment filter. One reference per whole figure, excluding captions and decorative branding. Only standalone display formulas count. Approximate rectangles marked visually on 300 × 400 thumbnail canvases before inspecting predictions. Same-class matches assigned greedily by descending intersection over union (IoU), cutoff 0.50. Coverage measures the fraction of reference rectangle area inside its assigned prediction. Small formulas are sensitive to annotation precision. This is a single-reviewer layout check, not a measurement of OCR accuracy. Two first pages of these papers appeared in the prior text pilot. No pages of the layout development paper are included.']
Path('HOLDOUT.md').write_text('\n'.join(lines)+'\n')
(root/'review.json').write_text(json.dumps(dict(rows=rows,pages=data)))
template=Path('dashboard/holdout.html')
if template.exists():
    (root/'index.html').write_text(template.read_text().replace('/*DATA*/',json.dumps(dict(rows=rows,pages=data)).replace('<','\\u003c')))
