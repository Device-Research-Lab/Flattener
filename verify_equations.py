"""Run with .venv-mu/bin/python after equation_read.py in .venv-ai."""
import json, re, subprocess, unicodedata
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET
import pymupdf
from equation_read import names, data, out

JS = """
const katex=require('./dashboard/node_modules/katex')
console.log(JSON.stringify(JSON.parse(require('fs').readFileSync(0,'utf8')).map(x=>{
 try{return katex.renderToString(x,{output:'mathml',displayMode:true,trust:false,maxExpand:500,maxSize:10})}
 catch{return null}
})))
"""

def body(s):
    s=s.replace(r'\[','').replace(r'\]','').strip()
    s=re.sub(r'\\tag\{[^{}]*\}|\\hspace\{[^{}]*\}', '', s).strip()
    s=re.sub(r'(\d)\\mathrm\{([a-z])\}\)',r'\1\2)',s)
    # A separate rightmost array cell sometimes holds the equation number.
    s=re.sub(r'&\s*\{*(?:\{\})?\(\d+[a-z]?\)\}*(?=\\end\{array\}$)', '', s)
    s=re.sub(r'(?:\{?\\(?:q?quad|eqno)\s*|\s+)\(\d+(?:\.\d+)?[a-z]?\)\}?$', '', s)
    return re.sub(r'(?<!\\right)[.,]$', '', s.strip())

def signature(e):
    tag=e.tag.split('}')[-1]
    if tag in ('annotation','mspace'):
        return ''
    children=[signature(c) for c in e if c.text != chr(0x2061)]
    if tag == 'msubsup' and not children[-1]:
        tag = 'msub'
        children.pop()
    if tag in ('mfrac','msqrt','mroot','mover','munder','munderover','msub','msup','msubsup'):
        if tag.startswith(('msub','msup','munder')):
            return children[0]+tag+'['+';'.join(children[1:])+']'
        return tag+'['+';'.join(children)+']'
    return ''.join((e.text or '').split()).replace('\u2061','')+''.join(children)

def canonical(tree):
    return signature(tree).rstrip('.,').replace('munderover[','msubsup[').replace('munder[','msub[')

def letters(s):
    return Counter(x for x in unicodedata.normalize('NFKC',s) if x.isalpha())

def check():
    rows=[]
    for i,v in data.items():
        assert re.fullmatch(r'[\w-]+',i)
        if not any(b['kind']=='formula' for p in v['pages'] for b in p['blocks']):
            continue
        with pymupdf.open('corpus/'+i+'.pdf') as doc:
            for n,p in enumerate(v['pages']):
                for b in p['blocks']:
                    if b['kind']!='formula':continue
                    pg=doc[n]
                    rect=pymupdf.Rect(b['rect'])*(pg.rect.height/p['size'][1])
                    rows.append((b['name'],pg.get_text(clip=rect)))
    assert [n for n,_ in rows]==names
    inputs=[json.loads((folder/(name+'.json')).read_text()) for name in names
            for folder in [Path('results/papers/raw'),out]]
    xml=json.loads(subprocess.check_output(['node','-e',JS],input=json.dumps([body(x['md']) for x in inputs]).encode(),timeout=30))
    report=[]
    for j,(name,source) in enumerate(rows):
        pair=inputs[2*j:2*j+2]
        trees=[ET.fromstring(x) if x else None for x in xml[2*j:2*j+2]]
        reasons=[]
        if any(t is None for t in trees) or any(x['incomplete'] for x in pair):
            reasons.append('parse or incomplete')
        elif canonical(trees[0])!=canonical(trees[1]):
            reasons.append('second reader')
        if trees[0] is not None and letters(source):
            expr=trees[0].find('.//{*}semantics')[0]
            extra=letters(''.join(expr.itertext()))-letters(source)
            if extra: reasons.append('extra letters: '+''.join(extra.elements()))
        report.append(dict(number=j+1,name=name,reasons=reasons))
        if reasons:print(j+1,reasons)
    (out.parent/'checks.json').write_text(json.dumps(report,indent=2))

if __name__=='__main__':
    check()
