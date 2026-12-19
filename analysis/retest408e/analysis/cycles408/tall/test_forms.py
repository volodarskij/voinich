from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from browser_test import checks,sync_playwright,url,exe
def cycle(browser,w):
    t=browser.new_page(viewport=dict(width=w,height=914),locale='ru-RU')
    t.route('http://**/*',lambda route:route.abort())
    t.route('https://**/*',lambda route:route.abort())
    err=[]
    t.on('pageerror',lambda e:(err.append(e),print('page error',e,flush=True)))
    t.set_default_timeout(12000)
    t.goto(url+'#forms/words/f71v.10/1')
    def snap(k):
        assert not err,err
        checks(t,'forms'+k+str(w))
        assert not t.evaluate('document.documentElement.scrollWidth>innerWidth+1')
    t.wait_for_selector('#fwQuery')
    assert t.locator('#fwName').inner_text()=='opalar'
    assert t.locator('#fwList option').count()==1808
    assert t.locator('#matches .fw-line').count()==6
    assert t.locator('.fw-line.fw-davis a').count()==2
    assert t.evaluate('D.forms.words.every(([id,i,w])=>R[byId.get(id)][5][i-1][0]===w)')
    assert t.evaluate("D.forms.ov.every(o=>D.upright[o.id]&&o.code[o.ix+1]==='l')")
    snap('open')
    t.locator('.fw-line.fw-davis summary').click()
    t.locator('.fw-line.fw-davis a[href="#text/f72r2.5/1"]').click()
    t.wait_for_selector('#selectedWord')
    t.locator('#formLinks a[href="#forms/oval/122"]').click()
    t.wait_for_selector('#foSet')
    assert t.locator('#foId option').count()==150
    assert t.locator('#ovalName').inner_text()=='okealar'
    assert '29' in t.locator('.fo-gauge').inner_text()
    snap('oval')
    t.locator('#foFrame button').nth(1).click()
    assert '32' in t.locator('.fo-gauge').inner_text()
    t.locator('#foSet').select_option('different')
    assert t.locator('#foId option').count()==11
    t.locator('#foId').select_option('82')
    assert 'alols' in t.locator('#content').inner_text()
    t.locator('#foHide').click()
    assert t.locator('#ovalName').count()==0
    assert 'f70v1.15' not in t.locator('#content').inner_text()
    t.locator('#forward').click()
    assert t.locator('#foId').input_value()=='85'
    t.locator('#foReveal').click()
    t.locator('#foSet').select_option('miss')
    assert t.locator('#foId option').count()==6
    t.locator('#foSet').select_option('same')
    assert t.locator('#foId option').count()==101
    t.locator('a[href="#forms/evidence"]').first.click()
    t.wait_for_selector('.fg-grid')
    snap('proof')
    t.locator('nav a[data-tab="forms"]').click()
    t.wait_for_selector('#fwName')
    t.fill('#fwQuery','fachys')
    t.keyboard.press('Enter')
    assert t.locator('#fwName').inner_text()=='fachys'
    assert t.locator('.fw-hits').count()==0
    snap('first')
    t.locator('#forward').click()
    assert t.locator('#fwName').inner_text()=='pshol'
    t.locator('#fwList').select_option('1806')
    assert t.locator('#forward').is_disabled()
    checks(t,'last',False)
    t.locator('#fwList').select_option('0')
    t.fill('#fwQuery','zzzz')
    assert t.locator('#fwList').is_disabled()
    t.fill('#fwQuery','f67r2.31');t.keyboard.press('Enter')
    assert t.locator('#fwName').inner_text()=='opcholdy'
    t.goto(url+'#forms/oval/69/different/auto')
    t.wait_for_selector('#foFrame')
    assert not err,err
    print(w,'OK',flush=True)
    t.close()
if __name__=='__main__':
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(exe[-1]) if exe else None)
        for w in ([int(x) for x in sys.argv[1:]] or (1390,390,812,320)):cycle(browser,w)
        browser.close()
