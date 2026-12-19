"""Optional local smoke test of both album variants (Playwright + Chromium)."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import tempfile,sys,shutil,os
A=Path(__file__).resolve().parent
def run():
    with tempfile.TemporaryDirectory() as home, sync_playwright() as api:
        os.environ["XDG_CONFIG_HOME"]=home+"/config"
        os.environ["XDG_CACHE_HOME"]=home+"/cache"
        browser=api.chromium.launch(executable_path=shutil.which('chromium'),env=dict(os.environ),headless=True,args=['--disable-background-networking','--host-resolver-rules=MAP * ~NOTFOUND'])
        for i,path in enumerate([A/'atlas'/'index.html',A.parents[1]/'Войнич_атлас_правок.html']):
            if not path.exists():continue
            errors=[]
            page=browser.new_page(viewport={'width':1330,'height':865},offline=True)
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.set_default_timeout(4300)
            page.goto(path.as_uri())
            def check(label,screen=False):
                assert not errors,errors[:2]
                page.wait_for_function('Array.from(document.querySelectorAll("main img")).every(x=>x.complete&&x.naturalWidth>0)')
                w=page.evaluate('document.documentElement.scrollWidth-window.innerWidth')
                assert w<=1,(label,w)
                if i==0 and screen and '--screens' in sys.argv:page.screenshot(path='/tmp/editor5-'+label+'.png')
            check('intro',True)
            assert page.locator('#ranking li').count()==5
            for value in page.locator('#model option').evaluate_all('os=>os.map(o=>o.value)'):
                page.select_option('#model',value)
                assert page.locator('#ranking li').count()==5
                if value=='all6':assert 'f8r' in page.locator('#ranking li').first.inner_text()
            for v in ['top','bottom','drop1','drop2','drop3','drop4','drop5','drop6','all']:
                page.click('[data-drop="'+v+'"]')
                assert 'f66v' in page.locator('#ranking li').first.inner_text()
            page.check('#outline')
            assert page.locator('#plant .rect').count()==20
            for value in ['inside','peer','other','parallel','herbal3','second','best']:
                page.click('[data-compare="'+value+'"]');check(value)
            page.click('[data-tab="case"]')
            page.wait_for_function("document.querySelectorAll('.index button').length===57")
            check('case',True)
            for x in range(1,58):
                page.evaluate('n=>pick(n)',str(x).zfill(2))
                check('case'+str(x))
                assert str(x).zfill(2) in page.locator('.detail .over').inner_text()
            page.fill('#caseQuery','f24v')
            assert page.locator('.index button').count()==2
            page.click('#reset');page.select_option('#caseGroup','core')
            assert page.locator('.index button').count()==26
            page.fill('#caseQuery','несуществующая')
            assert not page.locator('.index button').count()
            page.click('#reset');page.click('[data-case="01"]')
            page.click('.detail summary');check('reverse')
            page.click('[data-zoom="case01"]')
            page.click('#z4')
            assert page.locator('#zoom').is_visible()
            page.keyboard.press('Escape')
            page.click('[data-tab="tests"]');page.wait_for_selector('#fault');check('tests',True)
            page.click('#new');assert '673' in page.locator('#faultText').inner_text()
            page.click('#none');assert not page.locator('#fault .rect').count()
            assert page.locator('.track i').count()==93
            page.click('[data-tab="about"]');page.wait_for_selector('article.prose');check('sources')
            for width in (390,755,1000):
                page.set_viewport_size(dict(width=width,height=864))
                for tab in ('page','case','tests','about'):
                    page.click('[data-tab="'+tab+'"]')
                    page.wait_for_function("tab => document.querySelector('.tabs .current')?.dataset.tab===tab",arg=tab)
                    check(tab+str(width),width==390 and tab in ('page','case'))
            print('OK',path.name,'offline, controls, 57 entries, 4 layouts, JS errors',len(errors),flush=True)
            page.close()
        browser.close()
if __name__=='__main__':run()
