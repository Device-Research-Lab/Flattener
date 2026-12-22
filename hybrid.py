"""Manual region pilot for OSTI 3363571. Coordinates in the 911 x 1288 page preview."""
import hashlib, json, os, subprocess, sys, time
from pathlib import Path

regions = {
    5: [(477,532,'eq23'), (610,665,'eq24'), (697,752,'eq25')],
    6: [(499,582,'velocity'), (618,673,'eq26'), (1030,1069,'eq27')],
    10: [(440,996,'fig2')],
    14: [(530,626,'eq51'), (776,842,'eq52'), (877,952,'eq53')],
    17: [(115,962,'fig4')],
}
automatic = '--auto' in sys.argv
if automatic:
    sys.argv.remove('--auto')
    from routing import bands
    layout=json.loads(Path('results/layout/heron.json').read_text())
    regions=bands(layout['pages'])
root = Path('results/automatic' if automatic else 'results/hybrid')
assets = root/'assets'
assets.mkdir(exist_ok=True,parents=True)
source = Path('corpus/3363571.pdf')
sha = hashlib.sha256(source.read_bytes()).hexdigest()
assert sha == json.loads(Path('manifest.json').read_text())['3363571']['sha256']
if automatic: assert layout["source"]==sha
blocks = []
for n,items in regions.items():
    start = 115
    for a,b,name in items + [(1140,1140,'end')]:
        if a>start:
            blocks.append((n,start,a,f'text{n}_{start}'))
        if b>a:
            blocks.append((n,a,b,name))
        start=b

def extract():
    import pymupdf as pdf
    doc=pdf.open(source)
    for n,a,b,name in blocks:
        page=doc[n-1]
        unit=page.rect.height/1288
        rect=pdf.Rect(106,a,805,b)*unit
        fig=name.startswith('fig')
        if fig:
            with pdf.open() as target:
                out=target.new_page(width=rect.width,height=rect.height)
                out.show_pdf_page(out.rect,doc,n-1,clip=rect)
                target.save(assets/(name+'.pdf'),garbage=4,deflate=True)
        pix=page.get_pixmap(clip=rect,dpi=320 if fig else 180)
        pix.save(assets/(name+'.png'))

from region_ocr import infer

if __name__=='__main__':
    if len(sys.argv)>1:
        if sys.argv[1]=='extract':extract()
        else:infer(sys.argv[1],blocks,assets)
    else:
        for stage in ('extract','olmocr','paddle'):
            env='mu' if stage=='extract' else 'ai'
            subprocess.run([f'.venv-{env}/bin/python',__file__,stage]+(['--auto'] if automatic else []),check=True,env=dict(os.environ,HF_HUB_OFFLINE='1'))

def assemble():
    for n in regions:
        parts=[]
        for page,a,b,name in blocks:
            if page!=n:continue
            kind='figure' if name.startswith('fig') else 'text' if name.startswith('text') else 'equation'
            block=dict(name=name,kind=kind,rect=[106,a,805,b])
            if kind=='figure':
                block.update(md=f'![Original plot region](assets/{name}.png)\n\n[Original PDF region](assets/{name}.pdf)')
            else:
                block.update(json.loads((assets/(name+'.json')).read_text()))
            if kind=='text' and block.get('incomplete'):
                from PIL import Image
                if Image.open(assets/(name+'.png')).convert('L').getextrema()==(255,255):
                    continue
            parts.append(block)
        key=f'3363571-{n}'
        md='\n\n'.join(x['md'] for x in parts)
        result=dict(config=dict(source=sha,layout='heron' if automatic else 'manual',canvas=[911,1288],
                    worker=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()),
                    blocks=parts,md=md)
        (root/(key+'.md')).write_text(md)
        (root/(key+'.json')).write_text(json.dumps(result,indent=2))

if __name__=='__main__' and len(sys.argv)==1:
    assemble()
