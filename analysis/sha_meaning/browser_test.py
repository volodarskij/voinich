"""Optional end-to-end checks for the local reading room (Playwright)."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import tempfile,os
BASE=Path(__file__).resolve().parent
cache=Path.home()/'.cache/ms-playwright'
candidate=sorted(cache.glob('chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell'))
exe=os.getenv('VOYNICH_BROWSER') or (str(candidate[-1]) if candidate else None)

def main():
 with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=exe,args=['--disable-dev-shm-usage'])
    tab=browser.new_page(viewport={'width':1170,'height':920})
    tab.set_default_timeout(9000)
    errors=[];web=[]
    tab.on('pageerror',lambda err:errors.append(str(err)))
    tab.on('request',lambda r:web.append(r.url) if r.url.startswith(('http:','https:')) else None)
    root=Path(tempfile.mkdtemp(prefix='vms-qa-'))
    print('QA',root,flush=True)
    tab.goto((BASE/'index.html').as_uri())
    def check(name,shot=True):
        assert not errors,errors
        tab.evaluate("Promise.all(Array.from(document.images,el=>el.decode()))")
        width,doc,failed=tab.evaluate("[innerWidth,document.documentElement.scrollWidth,[...document.images].filter(el=>!el.naturalWidth).length]")
        assert doc<=width and not failed,(name,width,doc,failed)
        if shot:tab.screenshot(path=str(root/(name+'.png')),full_page=True)
    click=tab.click
    def nav(a):
        click('nav a[href="#'+a+'"]')
        tab.wait_for_selector('nav a[aria-current=page][href="#'+a+'"]')
    def has(el,val):assert val in tab.inner_text(el),(el,val,tab.inner_text(el)[:240])
    check('compare')
    has('#equal','1 группа')
    click('#mode button[value=collapse]');has('#equal','совпадает')
    click('#mode button[value=gc]');has('#equal','2 группы')
    click('#pair button[value=exact]');has('#equal','3 группы')
    click('#mode button[value=eva]');has('#equal','совпадает')
    click('[data-cell="1"][data-row="1"]');has('#lens','Группа 2')
    click('#hashes summary');has('#hashText','cba38df2')
    click('#marks')
    click('.scan')
    assert tab.is_visible('#zoom') and not tab.is_checked('#zoomMarks')
    click('#zoomMarks');click('#zoomDeep');check('zoom',False)
    tab.keyboard.press('Escape')
    assert not tab.is_visible('#zoom')
    nav('joins')
    has('#gapLength','24');has('#gapViews','f77r.14')
    assert tab.locator('.gapline').first.bounding_box()['width']>810
    check('joins')
    for k,n in [('cross',24),('split',21),('f23v',9),('f84r',14),('f77r',24)]:
        click('#gapcase button[value='+k+']')
        has('#gapLength',str(n))
        click('#gapmode button[value=raw]')
        asserted=tab.locator('#gapViews mark').all_inner_texts()
        assert len(asserted)==2 and len(set(asserted))==1 and len(asserted[0])==n
        if k=='f23v':has('#example','Исключение')
        if k=='f84r':has('#example','qoky')
        click('#gapmode button[value=old]')
        check('gc_'+k,k=='split')
        click('#gapmode button[value=space]')
        check(k,k in ('split','f23v'))
    assert tab.locator('#ballot button').count()==43
    for j in range(43):
        tab.locator('#ballot button').nth(j).click()
        has('#example','№ '+str(j+1)+' ·')
    tab.locator('#gapViews .scan').first.click()
    has('#zoomTitle','f77r.14')
    tab.keyboard.press('Escape')
    nav('labels');check('root')
    for j in range(7):
        click('tr[data-r="'+str(j)+'"] button')
        check('row'+str(j),False)
    click('#cases button[value=f75v]');check('pond')
    click('#cases button[value=f84r]');click('#merge')
    has('#mergeText','olokedy');check('nymph')
    nav('q')
    for j in ('ZL','IT','ZL+'):
        click('#reading button[value="'+j+'"]')
        check('q'+j,j=='ZL')
    nav('stars');check('stars')
    for i,k in enumerate(['okeey ary','otaraldy','okal']):
        click('#starlabel button[value="'+k+'"]');check('stars'+str(i),i!=2)
        click('#starView button[value=context]');check('context'+str(i))
        click('#starView button[value=count]')
    def hit(n):
        tab.wait_for_selector('#corpusLookup[data-count="'+str(n)+'"]')
    nav('key');hit(2);check('venus')
    has('#translation','venerisstella')
    has('#corpusLookup','pliny_II')
    click('#corpusLookup summary');has('#corpusLookup','требует a')
    click('#arbor');hit(1);has('#translation','arborisstella');has('#validation','месте 10')
    has('#corpusLookup','задано повтором 1')
    click('#berlin');hit(1);has('#corpusLookup','b4')
    has('#corpusLookup','задано повтором 3')
    has('#corpusLookup','месте 13')
    check('berlin')
    tab.fill('#phrase','АБВГДЕЁЖЗИЙКЛ')
    has('#validation','разные буквы')
    tab.fill('#phrase','ABCDEFGHIJK')
    has('#validation','из 13')
    tab.fill('#phrase','АБВГДЕЖЖЗИЙКЛ')
    has('#translation','абвгдежжзийкл')
    hit(0)
    tab.fill('#phrase','UENERISSTELLA')
    hit(2)
    # Stale lookups cannot populate an invalid or a more recent input.
    tab.evaluate("for(const s of ['ARBORISSTELLA','VENERISSTELLA','vnd lass sy stan']){const el=document.querySelector('#phrase');el.value=s;el.dispatchEvent(new Event('input'))}")
    hit(1);has('#corpusLookup','b4')
    tab.fill('#phrase','<img src=x>')
    has('#validation','небуквенные')
    assert not tab.inner_text('#corpusLookup')
    click('#venus');click('#tokens');hit(2);has('#translation','venerisstella')
    for width in [320,390,768,1024]:
        tab.set_viewport_size({'width':width,'height':820})
        for v in ('compare','joins','labels','q','stars','key'):
            nav(v);check(v+str(width),width==320)
            if v=='compare':
                click('#mode button[value=gc]');check('gc'+str(width),width==320)
            if v=='labels':
                for w in ['f75v','f84r']:
                    click('#cases button[value='+w+']');check(w+str(width),False)
            if v=='joins':
                click('#gapcase button[value=f23v]');check('f23v_'+str(width),False)
                click('#gapmode button[value=old]');check('old_'+str(width),False)
            if v=='key':
                click('#berlin');hit(1);check('berlin'+str(width),False)
    print('Errors',errors,'network',web,flush=True)
    assert not errors and not web
    browser.close()

if __name__=='__main__':main()
