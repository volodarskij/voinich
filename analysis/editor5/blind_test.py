"""Local behavioural test for the optional comparison exercise."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import tempfile,shutil,sys,os
F=Path(__file__).resolve().parents[2]/'Войнич_сравнить_почерки.html'
with tempfile.TemporaryDirectory() as home,sync_playwright()as api:
    browser=api.chromium.launch(executable_path=shutil.which("chromium"),headless=True,env={**os.environ,'XDG_CONFIG_HOME':home+'/config','XDG_CACHE_HOME':home+'/cache'},args=['--disable-background-networking','--host-resolver-rules=MAP * ~NOTFOUND'])
    for width in (1310,790,390,328):
        errors=[]
        page=browser.new_page(offline=True,viewport={'width':width,'height':891})
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.set_default_timeout(3900)
        page.goto(F.as_uri())
        def check(name,sc=False):
            page.wait_for_function('Array.from(document.images).every(i=>i.complete&&i.naturalWidth===164)')
            assert not errors,errors[:1]
            assert page.evaluate('document.documentElement.scrollWidth-innerWidth')<2,(name,width)
            if sc and '--screens'in sys.argv:page.screenshot(path='/tmp/letter'+str(width)+name+'.png',full_page=name=='key')
        check('intro',True)
        page.click('button[data-mode="full"]');check('full')
        assert page.locator('#anchor img,#rows img').count()==102
        assert 'f41r' not in page.locator('body').inner_text()
        page.click('#only'); assert 'Сначала' in page.inner_text('#status')
        page.click('button[data-mode="ns"]')
        page.click('#lineP .pick')
        page.click('#lineA .pick')
        page.click('#lineG .pick')
        page.click('#lineC .pick')
        assert 'три' in page.inner_text('#status')
        page.click('#only')
        assert page.locator('article').count()==3
        page.click('button[data-mode="ks"]');check('picks',width==390)
        page.click('#lineP .imgbtn[data-i="3"]');check('popup',width in (1310,390))
        page.keyboard.press('ArrowUp');page.keyboard.press('ArrowLeft')
        assert 'G' in page.inner_text('#dual')
        page.keyboard.press('Escape')
        page.fill('#notes','Наблюдения')
        with page.expect_download() as job:page.click('#download')
        assert 'Наблюдения' in job.value.path().read_text() and 'f41r'not in job.value.path().read_text()
        page.click('#reveal');check('reveal')
        assert 'f41r' in page.inner_text('#result') and 'f57r' in page.inner_text('#result')
        page.click('#only');page.click('button[data-mode="full"]')
        check('key',width==1310)
        assert page.locator('.meta a').count()==96
        assert page.inner_text('#rows').count('*')==7
        page.click('#lineJ .imgbtn[data-i="1"]')
        assert 'f112r.45' in page.inner_text('#dual') and 'В этой строке — ZL' in page.inner_text('#dual')
        check('variant')
        page.keyboard.press('Escape')
        page.click('#reset');page.click('#reveal')
        assert page.inner_text('#count')=='0 из 3'
        check('finish')
        print('OK',width,'full, n, k, filters, key, zoom, notes, errors',len(errors),flush=True)
        page.close()
    browser.close()
