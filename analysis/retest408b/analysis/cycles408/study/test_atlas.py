"""Offline browser test for both key tables, all 299 views and the four transfers."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import sys
exe=sorted((Path.home()/'.cache/ms-playwright').glob('chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell'))
root=Path(__file__).resolve().parents[3]
url=(root/'Два_ключа.html').as_uri()
def test(t,width):
    errors=[]
    t.on('pageerror',lambda e: (errors.append(e),print('page error',e,flush=True)))
    t.route('http://**/*',lambda route:route.abort())
    t.route('https://**/*',lambda route:route.abort())
    t.set_default_timeout(3900)
    t.goto(url)
    def snap(where,save=True):
        if save:t.screenshot(path='/tmp/atlas408_'+where+str(width)+'.jpg',quality=89)
        assert not errors,(where,errors)
        dims=t.evaluate('''() => [document.documentElement.scrollWidth-innerWidth,...[...document.querySelectorAll('.img')].map(e=>{let b=e.getBoundingClientRect();return b.width<20||b.height<10||getComputedStyle(e).backgroundImage==='none'?2:0})]''')
        assert dims[0]<=1 and not any(dims[1:]),(where,dims[:15])
    def jump(hash):
        t.evaluate('(u)=>{history.replaceState(null,"","#"+u);draw()}',hash)
    snap('demo')
    assert t.locator('#demo-grid .card').count()==12
    assert t.evaluate('checkAll().map(v=>v.hits)')==[12,12]
    t.locator('[data-mode="ten"]').click()
    assert t.locator('#demo-grid .card').count()==10
    assert t.evaluate('checkAll().map(v=>v.hits)')==[10,10]
    t.locator('[data-mode="twelve"]').click()
    t.locator('#demo-grid .card').first.click()
    t.wait_for_selector('#tweak')
    assert t.locator('.target b').all_text_contents()==['PI','MA']
    snap('label')
    t.select_option('#first','x');t.select_option('#second','y')
    t.locator('#tweak button').click()
    assert t.locator('.target b').all_text_contents()==['XY','MA']
    assert t.evaluate('checkAll().map(v=>v.hits)')==[11,12]
    t.select_option('#which','1');t.select_option('#first','z');t.select_option('#second','z')
    t.locator('#tweak button').click()
    assert t.locator('.target b').all_text_contents()==['XY','ZZ']
    snap('changed',False)
    t.locator('#reset').click()
    assert t.locator('.target b').all_text_contents()==['PI','MA']
    jump('all')
    assert t.locator('#results .card').count()==299
    snap('all')
    for key,n in [('agreed',199),('one',171),('dispute',100),('gresh',80),('changed',0),('',299)]:
        t.select_option('#subset',key)
        assert t.locator('.card').count()==n
    t.fill('#query','otaiin')
    assert t.locator('.card').count()>=2
    t.locator('#clear').click()
    t.select_option('#panel','f72r2')
    assert t.locator('.card').count()==29
    jump('label/f70v2.22');snap('dispute')
    jump('label/f72r3.18');assert 'DY' in t.locator('main').inner_text() and 'ST' in t.locator('main').inner_text()
    jump('book')
    for j in (0,1):
        t.select_option('#book-choice',str(j))
        assert t.locator('td.current').count()==2
        t.select_option('#c0','a');t.select_option('#n1','3')
        assert t.locator('td.current').count()==2
    snap('book')
    for j,n in enumerate([5,4,5,4],1):
        jump('test/'+str(j));assert t.locator('.scroll').first.locator('tbody tr').count()==n
        snap('test'+str(j),j==3)
    jump('near');snap('near')
    jump('about');snap('about',False)
    jump('label/constructor');snap('unsafe',False)
    t.evaluate('''() => {
      for(const id of ids){
       label(id);
       if(document.querySelectorAll('main .img').length<2)throw Error('Missing photo '+id)
      }
    }''')
    assert not errors
    print(width,'OK',flush=True)
if __name__=='__main__':
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(exe[-1]) if exe else None)
        for width in ([int(x) for x in sys.argv[1:]] or [1370,390]):
            t=browser.new_page(viewport=dict(width=width,height=895),locale='ru-RU')
            test(t,width);t.close()
        browser.close()
