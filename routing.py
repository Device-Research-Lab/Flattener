"""Single-column routing. No page-specific coordinates or ground truth."""
from math import ceil,floor

def area(b):
    return max(0,b[2]-b[0])*max(0,b[3]-b[1])

def overlap(a,b):
    return area([max(a[0],b[0]),max(a[1],b[1]),min(a[2],b[2]),min(a[3],b[3])])

def select(raw):
    kept=[]
    for item in sorted(raw,key=lambda x:-area(x["box"])):
        label,b=item["label"],item["box"]
        if label not in ("picture","formula") or not area(b):
            continue
        if label=="picture" and any(k["label"]==label and overlap(k["box"],b)>=.95*area(b) for k in kept):
            continue
        kept.append(item)
    return sorted(kept,key=lambda x:x["box"][1])

def bands(pages):
    out={}
    for page,r in pages.items():
        n=int(page)
        out[n]=[]
        for i,x in enumerate(select(r["raw"])):
            _,a,_,b=x["box"]
            kind="fig" if x["label"]=="picture" else "eq"
            start,end=max(115,floor(a)-7),min(1140,ceil(b)+7)
            if start>=end or (out[n] and start<out[n][-1][1]):
                raise ValueError(f"Inspect ambiguous bands on {n}")
            out[n].append((start,end,f"{kind}{n}_{i}"))
    return out
