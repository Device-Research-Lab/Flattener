import json, sys, re
from pathlib import Path
from region_ocr import infer

out = Path("results/verify/paddle")
out.mkdir(parents=True,exist_ok=True)
data=json.loads(Path("results/papers/comparison.json").read_text())
names=list(dict.fromkeys(b["name"] for d in data.values() for p in d["pages"] for b in p["blocks"] if b["kind"]=="formula"))
for name in names:
    assert re.fullmatch(r'eq_[\w-]+',name)
    dest=out/(name+".png")
    if not dest.is_symlink():
        dest.symlink_to(Path("../../papers/raw")/dest.name)
if __name__=="__main__":
    selected=[names[int(i)-1] for i in sys.argv[1:]] or names
    infer("paddle", [(None,None,None,n) for n in selected], out, formula=True)
