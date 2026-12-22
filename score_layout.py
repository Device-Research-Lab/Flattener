"""Compare whole figures and display math against visual reference regions."""
import json
from pathlib import Path
from PIL import Image
from hybrid import regions,sha
from routing import area,overlap,select,bands

root=Path('results/layout')
runs={k:json.loads((root/(k+'.json')).read_text()) for k in ['mu','heron']}
assert all(r['source']==sha for r in runs.values())
auto=bands(runs['heron']['pages'])
report={}
for n,items in regions.items():
    key=f'3363571-{n}'
    im=Image.open(f'results/{key}.png').convert('L')
    refs=[]
    for a,b,name in items:
        ink=im.crop((106,a,805,b)).point(lambda v:255 if v<190 else 0)
        x,y,u,v=ink.getbbox()
        refs.append(dict(name=name,box=[x+106,y+a,u+106,v+a],label='picture' if name.startswith('fig') else 'formula'))
    result=dict(refs=refs,engines={})
    for engine in ['mu','heron','filtered','routed']:
        run=runs['mu' if engine=='mu' else 'heron']['pages'][str(n)]
        preds=[x for x in run['raw'] if x['label'] in ('formula','picture')]
        if engine=='filtered':preds=select(preds)
        if engine=='routed':
            preds=[dict(label='picture' if name.startswith('fig') else 'formula',box=[106,a,805,b]) for a,b,name in auto[n]]
        pairs=[]
        for i,r in enumerate(refs):
            for j,p in enumerate(preds):
                if r['label']!=p['label']:continue
                a,b=r['box'],p['box']
                common=overlap(a,b)
                pairs.append((common/(area(a)+area(b)-common),i,j,common/area(a)))
        matches={}
        used=set()
        for iou,i,j,coverage in sorted(pairs,reverse=True):
            if i in matches or j in used or not iou:continue
            matches[i]=dict(pred=j,iou=iou,coverage=coverage)
            used.add(j)
        result['engines'][engine]=dict(preds=preds,matches=matches)
    report[key]=result
(root/'scores.json').write_text(json.dumps(report,indent=2))
lines=['# Layout pilot','', '| Detector | Raw or retained boxes | Matches at IoU ≥ 0.50 | Precision | Recall | ≥99% reference area covered |','|---|---:|---:|---:|---:|---:|']
for k in ['mu','heron','filtered','routed']:
    rows=[v['engines'][k] for v in report.values()]
    count=sum(len(r['preds']) for r in rows)
    total=sum(len(v['refs']) for v in report.values())
    m=[x for r in rows for x in r['matches'].values()]
    hits=sum(x['iou']>=.5 for x in m)
    covered=sum(x['coverage']>=.99 for x in m)
    if k!='routed':
        lines.append(f'| {k} | {count} | {hits} | {hits/count:.1%} | {hits/total:.1%} | {covered}/{total} |')
    else:lines.extend(['',f'Padded full-width crop bands covered at least 99% of {covered}/{total} reference rectangles.'])
    print(k,[(round(x['iou'],2),round(x['coverage'],3)) for x in m])
lines.extend(['','## Local timing',''])
for k,r in runs.items():
    t=[p['seconds'] for p in r['pages'].values()]
    lines.append(f'* {k} startup {r["startup"]:.2f} s, first page {t[0]:.3f} s, remaining four mean {sum(t[1:])/4:.3f} s.')
Path('LAYOUT.md').write_text('\n'.join(lines)+'\n')
