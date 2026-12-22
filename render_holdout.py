from pathlib import Path
import hashlib,json
import pypdfium2 as pdf
from PIL import Image,ImageDraw
root=Path('results/holdout')
root.mkdir(exist_ok=True)
sheet=Image.new('RGB',(1500,840),'white')
for j,(i,r) in enumerate((i,r) for i,r in json.loads(Path('manifest.json').read_text()).items() if i!='3363571'):
    p=Path('corpus',i+'.pdf')
    assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
    doc=pdf.PdfDocument(p)
    for n in [3]+[k for k in range(1,len(doc)+1) if k!=3]:
        page=doc[n-1]
        dest=root/f'{i}-{n}.png'
        if not dest.exists():
            page.render(scale=1288/max(page.get_size())).to_pil().save(dest)
        if n==3:
            im=Image.open(dest)
            im.thumbnail((300,400))
            x,y=j%5*300,j//5*420
            sheet.paste(im,(x,y))
            ImageDraw.Draw(sheet).text((x,y+402),i,fill='black')
    sheet.save(root/'reference.png')
