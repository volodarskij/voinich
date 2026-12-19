"""Optional local UI smoke test. Playwright and Chromium are only needed here."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import tempfile,shutil,os
with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
    app=pw.chromium.launch(env={**os.environ,'HOME':tmp,'XDG_CONFIG_HOME':tmp,'XDG_CACHE_HOME':tmp},executable_path=shutil.which('chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    for width in [1240,390]:
        p=app.new_page(viewport=dict(width=width,height=920))
        p.route('https://**', lambda route: route.abort())
        err=[]
        p.on('pageerror',lambda error:err.append(error))
        p.goto(Path(__file__).with_name('atlas.html').resolve().as_uri())
        def check():
            assert not err,err
            assert p.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
            print(width,p.locator('#counts').inner_text())
        check()
        assert p.locator('.matrix button').count()==64
        p.screenshot(path='/tmp/intersect-'+str(width)+'.png')
        p.locator('button[data-w="qokedy"]').click()
        assert p.locator('h2').inner_text()=='qokedy'
        p.locator('#label').select_option('multi');check()
        assert 0<p.locator('.matrix button').count()<64
        p.locator('#reset').click();check()
        assert p.evaluate('results.length')==7083
        p.locator('#more').click()
        assert p.locator('button[data-w]').count()==120
        p.locator('#query').fill('^otedy$');check()
        assert p.evaluate('results.length')==1
        p.locator('#near').select_option('both');check()
        p.locator('#query').fill('zzz');check()
        assert p.evaluate('results.length')==0
        for j in [2,3,4]:
            p.locator(f'button[data-pre="{j}"]').click();check()
        assert p.locator('h2').inner_text()=='shedy'
        with p.expect_download() as e: p.locator('#export').click()
        assert 'shedy' in Path(e.value.path()).read_text()
        with p.expect_popup() as pop:p.locator('a[href$="#f78r.8"]').first.click()
        pop.value.wait_for_load_state('domcontentloaded')
        assert pop.value.url.endswith('reader.html#f78r.8')
        p.close()
    app.close()
