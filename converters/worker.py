import sys,time,json,subprocess,tempfile,traceback
from pathlib import Path
kind=sys.argv[1]
limit=int(sys.argv[2]) if len(sys.argv)>2 else 3000
ai=kind in ('olmocr','paddle')
model=None

def convert(key):
    global model,processor
    paper,page=key.split('-')
    src='corpus/'+paper+'.pdf'
    if kind=='poppler':
        return subprocess.check_output(['pdftotext','-f',page,'-l',page,src,'-']).decode()
    if kind=='mu':
        import pymupdf4llm
        return pymupdf4llm.to_markdown(src,pages=[int(page)-1],show_progress=False)
    if kind=='od':
        import opendataloader_pdf
        with tempfile.TemporaryDirectory() as tmp:
            opendataloader_pdf.convert(src,output_dir=tmp,pages=page,format='markdown',image_output='off',quiet=True)
            return next(Path(tmp).glob('*.md')).read_text()
    from mlx_vlm import load,generate
    from mlx_vlm.prompt_utils import apply_chat_template
    if model is None:
        model,processor=load('results/models/'+kind,trust_remote_code=False)
    prompt='OCR:' if kind=='paddle' else 'Attached is one page of a document that you must process. Just return the plain text representation of this document as if you were reading it naturally. Convert equations to LaTeX and tables to HTML. Remove headers and footers. Read any dual column PDFs column by column from left to right. Do not hallucinate.'
    query=apply_chat_template(processor,model.config,prompt,num_images=1)
    res=generate(model,processor,query,image=['results/'+key+'.png'],max_tokens=limit,temperature=0,verbose=False)
    if res.generation_tokens>=limit:
        return dict(md=res.text,error=f'Truncated at {limit} tokens')
    return res.text

for line in sys.stdin:
    key=line.strip()
    start=time.perf_counter()
    try:
        md=convert(key)
        if isinstance(md,dict):
            info=md
        elif not md.strip():raise ValueError('empty output')
        else:info=dict(md=md)
    except Exception:
        info=dict(error=traceback.format_exc())
    info['seconds']=time.perf_counter()-start
    if ai and model is not None:
        import mlx.core as mx
        info['mlxMB']=mx.get_peak_memory()/1e6
    print('RESULT'+json.dumps(info),flush=True)
