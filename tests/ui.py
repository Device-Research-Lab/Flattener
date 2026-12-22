from pathlib import Path

from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    b = pw.chromium.launch()
    p = b.new_page(offline=True)
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.goto(Path("results/index.html").absolute().as_uri())
    assert p.locator("img").evaluate("e=>e.naturalWidth") > 0
    p.select_option("#first", "mu")
    p.select_option("#second", "od")
    p.check("#raw")
    assert p.locator("article pre").count() == 2
    p.click("#plus")
    p.locator("footer input").first.fill("test")
    p.select_option("#paper", "3740267")
    assert "continuity" in p.inner_text("#diff")
    with p.expect_download():
        p.click("#exportBtn")
    p.set_viewport_size(dict(width=390, height=844))
    assert p.evaluate("document.body.scrollWidth<=innerWidth")
    assert not errors, errors
    b.close()
