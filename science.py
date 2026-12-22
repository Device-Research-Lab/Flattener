"""Offline preview of extracted notation. Never repair or evaluate expressions."""
import html
import re
from pathlib import Path
import json

notes = json.loads(Path('dashboard/science.json').read_text())
math = re.compile(r'\\\[.*?\\\]|\\\(.*?\\\)|\$\$.*?\$\$|\$[^$\n]+\$|\\begin\{(equation\*?|align\*?)\}.*?\\end\{\1\}', re.S)

def preview(md, renderer):
    pieces = []
    def hold(m):
        raw = m[0]
        block = raw.startswith(('\\[','$$','\\begin'))
        cut = 2 if raw.startswith(('\\[','\\(','$$')) else 1
        body = raw if raw.startswith('\\begin') else raw[cut:-cut]
        pieces.append(f'<span class="tex {"display" if block else ""}">{html.escape(body)}</span>')
        return f'FLATTERFORMULA{len(pieces)-1}END'
    rendered = renderer.render(math.sub(hold,md))
    return re.sub(r'FLATTERFORMULA(\d{1,6})END',lambda m:pieces[int(m[1])] if int(m[1])<len(pieces) else m[0],rendered)

def hybrid_preview(blocks, renderer, folder='hybrid'):
    output=[]
    for block in blocks:
        name=block['name']
        if not re.fullmatch(r'[a-z0-9_]+',name):
            raise ValueError(name)
        base=folder+'/assets/'+name
        if block['kind']=='figure':
            output.append(f'<div class="sourcePlot"><a href="{base}.pdf" target="_blank">Open original figure PDF ↗</a><img src="{base}.png" alt="Direct PDF extraction"></div>')
            continue
        if block.get('incomplete'):
            output.append('<strong>Incomplete extraction</strong>')
        if block['kind']=='equation':
            output.append(f'<div class="eqPair"><small>PDF crop · original</small><img src="{base}.png" alt="Original equation"><small>olmOCR · unverified</small>')
        output.append(preview(block['md'],renderer))
        if block['kind']=='equation':
            output.append('</div>')
    return ''.join(output)
