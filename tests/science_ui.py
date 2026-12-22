from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    b = pw.chromium.launch()
    p = b.new_page(offline=True, viewport={"width":1500,"height":960}, device_scale_factor=.6)
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.goto(Path("results/index.html").absolute().as_uri()+"#3363571-5")
    for n in [5,6,10,14,17]:
        p.click(f'[data-page="3363571-{n}"]')
        assert p.locator("article").count()==2
        assert p.locator(".scan img").evaluate("e=>e.decode().then(()=>e.naturalWidth)")>0
        assert p.input_value('#first')=='automatic'
        assert p.input_value('#second')=='hybrid'
        for layer in ['mu','heron','routed','','filtered']:
            p.select_option('#layer',layer)
            assert p.locator('.sheet svg').count()==int(bool(layer))
            if layer=='routed':
                assert '100.0%' in p.inner_text('#metrics')
            if layer=='heron' and n in (10,17):
                assert p.locator('.sheet rect').count()==5
        assert p.locator('.check').first.inner_text()!='Unverified output'
        if n in (10,17):
            assert p.locator('.sourcePlot img').first.evaluate('e=>e.decode().then(()=>e.naturalWidth)')>1800
            assert Path('results',p.locator('.sourcePlot a').first.get_attribute('href')).is_file()
        if n in (5,6,14):
            assert p.locator('.eqPair img').count()==6
            assert p.locator('.eqPair .katex-display').count()==6
            for a in p.locator('article').all():
                print(n,a.locator('.katex-display').count(),a.locator('.invalid').count())
                assert a.locator('.katex-display').count()>0
        if n==14:
            p.screenshot(path='results/formulas.png')
        p.check('#raw')
        assert p.locator('article pre').count()==2
        p.uncheck('#raw')
        p.select_option('#second','olmocr')
        p.select_option('#second','paddle')
        assert p.input_value('#second')=='paddle'
    assert not errors,errors
    b.close()
