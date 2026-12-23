"""Browser acceptance tests for CI. Run after pipeline.py."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import csv, os,sys

root=Path(__file__).resolve().parent
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROME_BIN') or None)
    page=browser.new_page(viewport={'width':1440,'height':1050})
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((root/'docs/index.html').as_uri())
    assert '10,000' in page.locator('#stats').inner_text()
    if '--capture' in sys.argv:
        page.screenshot(path=str(root/'overview.png'))
    for idx in range(7):
        page.locator('nav button').nth(idx).click()
        assert page.locator('#view article').count()
    page.select_option('#Service','Imaging')
    assert '3,397' in page.locator('#stats').inner_text()
    page.click('#reset')
    page.fill('#search','PA-0092')
    page.click('button[data-id="PA-0092"]')
    assert 'Patient not resolved' in page.locator('dialog').inner_text()
    page.keyboard.press('Escape')
    with page.expect_download() as dl:
        page.click('#export')
    assert len(list(csv.reader(dl.value.path().open())))==2
    page.click('#reset')
    page.select_option('#Owner','Privacy')
    page.select_option('#Severity','Low')
    assert 'No matching' in page.locator('#view').inner_text()
    page.click('#reset')
    page.set_viewport_size({'width':390,'height':844})
    for idx in range(7):
        page.locator('nav button').nth(idx).click()
        assert page.evaluate('document.body.scrollWidth<=innerWidth'),idx
    assert not errors,errors
    browser.close()
    print('Seven views, mobile width, filters, history and CSV selection passed.')
