from playwright.sync_api import sync_playwright
from pathlib import Path
with sync_playwright() as pw:
    b=pw.chromium.launch()
    p=b.new_page(offline=True)
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto(Path('results/index.html').absolute().as_uri())
    p.click('a[href="holdout/index.html"]')
    p.wait_for_selector('#boxes rect',state='attached')
    assert p.locator('#paper option').count()==10
    assert p.locator('#boxes rect').count()==4
    for f in ['flags','low','scored','all']:
        p.select_option('#filter',f)
        assert p.locator('#page').input_value()
        p.click('#plus')
        p.select_option('#layer','raw')
        p.select_option('#layer','off')
        assert not p.locator('#boxes rect').count()
        p.select_option('#layer','filtered')
    p.click('#next')
    assert p.locator('#scan').evaluate('e=>e.decode().then(()=>e.naturalWidth)')>0
    assert not errors,errors
    b.close()
