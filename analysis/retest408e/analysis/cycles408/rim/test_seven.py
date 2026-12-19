"""Local, offline regression of both the interface and the live calculations."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import sys
H=Path(__file__).resolve().parent
exe=sorted((Path.home()/'.cache/ms-playwright').glob('chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell'))
root=H.parents[2]
url=(root/'Семь_подписей.html').as_uri()
def test(t,width):
    errors=[]
    t.on('pageerror',lambda e: (errors.append(e),print('page error',e,flush=True)))
    t.route('http://**/*',lambda route:route.abort())
    t.route('https://**/*',lambda route:route.abort())
    t.set_default_timeout(10000)
    t.goto(url)
    def snap(where,save=True,el=None):
        assert not errors,errors
        t.wait_for_function('document.querySelector("main h1")&&Array.from(document.querySelectorAll("main img")).every(x=>x.complete && x.naturalWidth>0)')
        t.evaluate('size()')
        extra=t.evaluate('document.documentElement.scrollWidth-innerWidth')
        assert extra<=1,(where,width,extra,t.evaluate('[...document.querySelectorAll("body :not(img)")].filter(e=>e.getBoundingClientRect().right>innerWidth).map(e=>[e.localName,e.id,e.className]).slice(0,12)'))
        assert t.evaluate('Array.from(document.querySelectorAll("img")).every(el=>el.style.transform.startsWith("scale("))')
        if save:
            obj=t.locator(el).first if el else t
            obj.screenshot(path='/tmp/season408_'+where+str(width)+'.jpg',quality=87)
    def go(hash):
        t.evaluate('h=>{history.replaceState(null,"","#"+h);render(true)}',hash)
    snap('start')
    assert t.inner_text('#score')=='12'
    assert t.evaluate('D.placement.every(p=>Number(p.agreements)===dataPair(+p.year,+p.start,+p.direction).count)')
    assert t.evaluate('Object.values(D.groups).flat().length')==386
    t.locator('#more').click()
    assert t.inner_text('#score')!='12'
    t.locator('#reverse').click()
    snap('reverse',False)
    t.locator('#best').click()
    assert t.inner_text('#score')=='12'
    t.select_option('#book','1482')
    assert t.inner_text('#score')=='10'
    t.locator('.pin[value="6"]').first.click()
    snap('1482',True,'.compare>section')
    t.select_option('#book','1485')
    assert t.inner_text('#score') in ['4','6']
    t.select_option('#book','1494')
    assert t.inner_text('#score')=='12'
    t.locator('#labels').click()
    assert t.locator('.pin').count()==0
    t.locator('#labels').click()
    t.locator('nav a[href="#page"]').click()
    t.wait_for_selector('#section')
    snap('page')
    assert t.input_value('#line')=='22'
    t.select_option('#line','28')
    t.locator('.groups button').last.click()
    assert 'группа 2' in t.locator('.reading').text_content()
    t.select_option('#section','13')
    snap('inside',False)
    for i in [3,7,9,38,53,71]:
        go('page/f67r2.'+str(i))
        snap('lines'+str(i),False)
    print(width,'comparison OK',flush=True)
    go('rays/19')
    snap('sun')
    assert t.inner_text('#rms')=='2,71°'
    t.locator('#mask').click()
    assert t.inner_text('#rms')=='2,54°'
    snap('masked')
    t.locator('#fitType button').last.click()
    t.locator('#findJoin').click()
    assert t.inner_text('#rms')=='2,66°'
    assert t.evaluate('[...document.querySelectorAll(".pin[aria-pressed=true]")].map(b=>b.value)')==['20']
    t.locator('#mask').click()
    t.locator('[data-action="fit"][value="0"]').click()
    snap('regular',False)
    go('rays/19')
    snap('p',True,'section.card')
    go('stars/f67r1.12')
    snap('star')
    assert t.locator('.pin').count()==12
    t.locator('#small').click();t.locator('#small').click()
    t.locator('#starMode button').last.click()
    snap('dense')
    t.select_option('#starLocus','f68r3.1')
    t.locator('.groups button').nth(20).click()
    assert 'группа 20' in t.locator('.reading').text_content()
    snap('double',True,'section.card')
    print(width,'stars OK',flush=True)
    go('rim/25')
    snap('rim')
    t.locator('#spot').fill('36')
    assert 'Сгиб' in t.locator('main article').first.inner_text()
    t.locator('#measure button').last.click()
    snap('fold',False)
    go('sky')
    snap('sky')
    t.locator('#skyBasis button').last.click()
    assert 'запас' in t.inner_text('#freeError')
    for s in ['Cologne','other']:
        for y in (1001,1300,1404):
            go(f'sky/{s}/{y}')
            snap('date',False)
    go('test')
    snap('test')
    t.locator('#where button').last.click()
    t.locator('#trans button').last.click()
    assert '0,157' in t.locator('.bignum').text_content()
    snap('okal',True,'main>article.card')
    snap('proof',True,'main>section.card')
    go('source')
    snap('source',False)
    assert not errors,errors
    print(width,'all seven comparisons OK',flush=True)
if __name__=='__main__':
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(exe[-1]) if exe else None)
        for width in ([int(x) for x in sys.argv[1:]] or [1370,390]):
            t=browser.new_page(viewport=dict(width=width,height=920),locale='ru-RU')
            test(t,width);t.close()
        browser.close()
