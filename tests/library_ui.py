"""Exercise the generated file URLs with network access disabled."""

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

root = Path("results/papers")
papers = json.loads((root / "comparison.json").read_text())
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(
        offline=True, viewport={"width": 1440, "height": 940}, device_scale_factor=0.6
    )
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto((root / "index.html").absolute().as_uri())
    assert page.locator("#paper option").count() == len(papers)
    assert page.locator("#library tr").count() == len(papers)
    for key, d in papers.items():
        page.select_option("#paper", key)
        assert page.locator("#page option").count() == len(d["pages"])
        count = 0
        for j, entry in enumerate(d["pages"]):
            page.select_option("#page", str(j))
            page.evaluate("Promise.all(Array.from(document.images,e=>e.decode()))")
            assert (
                page.locator("#marks button").count()
                == page.locator(".block").count()
                == len(entry["blocks"])
                > 0
            )
            count += page.locator(".invalid").count()
            if j == 0:
                page.locator("#marks button").first.evaluate("e=>e.click()")
                assert page.locator(".block.selected").count() == 1
                page.locator(".block").last.evaluate("e=>e.click()")
                assert page.locator("#marks .selected").count() == 1
                page.click("#raw")
                assert page.locator("pre").text_content() == entry["md"]
                page.click("#render")
            if d["collection"].startswith("Stanford") and j == 2:
                page.screenshot(path="results/" + key + "-preview.png")
        if page.locator("#review").is_enabled():
            page.select_option("#review", index=1)
            assert page.inner_text("#notice")
        page.check("#whole")
        assert page.locator(".part").count() == len(d["pages"])
        page.click("#raw")
        assert page.locator("pre").text_content() == d["md"]
        page.click("#render")
        page.uncheck("#whole")
        print(
            key,
            len(d["pages"]),
            "pages,",
            count,
            "inline or display render warnings",
            flush=True,
        )
    page.fill("#annotation", "test note")
    page.select_option("#rating", index=1)
    saved = page.input_value("#page")
    page.select_option("#page", "0" if saved != "0" else "1")
    assert not page.input_value("#annotation")
    page.select_option("#page", saved)
    assert page.input_value("#annotation") == "test note"
    with page.expect_download():
        page.click("#export")
    page.set_viewport_size(dict(width=390, height=844))
    assert page.evaluate("document.body.scrollWidth<=innerWidth")
    assert not errors, errors
    browser.close()
