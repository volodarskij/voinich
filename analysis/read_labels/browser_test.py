"""Optional local inspection of each plate, in the supplied Playwright browser."""
import os,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
base=Path(__file__).resolve().parent
cache=Path.home()/'.cache/ms-playwright'
picked=sorted(cache.glob('chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell'))
exe=os.getenv('VOYNICH_BROWSER') or (str(picked[-1]) if picked else None)
root=Path(tempfile.mkdtemp(prefix='ms408-labels-'))
print(root,flush=True)
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=exe)
    tab=b.new_page(viewport={'width':1140,'height':900})
    tab.set_default_timeout(12000)
    errors=[];web=[]
    tab.on('pageerror',lambda e:errors.append(str(e)))
    tab.on('request',lambda r:web.append(r.url) if r.url.startswith(('http:','https:')) else None)
    tab.goto((base/'index.html').as_uri())
    assert tab.locator('option').count()==19
    def check(i):
        tab.wait_for_function('n=>current===n',arg=i)
        tab.evaluate("document.getElementById('photo').decode()")
        assert tab.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert tab.evaluate('document.querySelectorAll("tbody tr").length===data[current].zl.length-1')
        assert tab.evaluate('document.querySelectorAll(".best").length===data[current].guess.split(" / ").length')
        assert tab.evaluate('document.getElementById("photo").naturalWidth>1500')
        assert not errors,errors
    for i in range(19):
        tab.locator('select').select_option(str(i));check(i)
        if i in (0,1,13,15,18):
            tab.screenshot(path=root/(str(i)+'.png'),full_page=False)
        if i in (0,1,12,13,14,15,18):
            tab.locator('figure .plate').screenshot(path=root/('view'+str(i)+'.png'))
    tab.locator('#next').click();check(0)
    tab.locator('#prev').click();check(18)
    tab.locator('#zoom').click()
    assert tab.evaluate("wide")
    tab.locator('#zoom').click()
    tab.set_viewport_size({'width':320,'height':915})
    for i in (0,1,13,18):
        tab.locator('select').select_option(str(i));check(i)
    tab.screenshot(path=root/'narrow.png',full_page=True)
    assert not errors and not web,(errors,web)
    print('Gallery OK',flush=True)
    b.close()
