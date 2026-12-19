"""Reproduce the local interface walk-through in Chromium. No network needed."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import tempfile,sys
cache=Path.home()/'.cache/ms-playwright'
exe=sorted(cache.glob('chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell'))
root=Path(__file__).resolve().parent
url=(root/'index.html').as_uri()
def checks(t,name,snap=True):
    t.wait_for_function('document.readyState==="complete"')
    t.evaluate('Promise.all([...document.images].map(img=>img.decode()))')
    t.evaluate('resizePics()')
    vals=t.evaluate('''() => ({errors:document.querySelectorAll(".err").length,extra: document.documentElement.scrollWidth-innerWidth, widths:Array.from(document.images).filter(img=>!img.naturalWidth).length})''')
    assert all(v<=1 for v in vals.values()) and not vals['errors'] and not vals['widths'],(name,vals)
    if snap:t.screenshot(path='/tmp/atlas408_'+name+'.jpg',quality=84)
def run(w):
    t=browser.new_page(viewport=dict(width=w,height=880),locale='ru-RU')
    errors=[]
    t.on('pageerror',lambda e: (errors.append(e),print('page error',e,flush=True)))
    t.route('http://**/*',lambda route:route.abort())
    t.route('https://**/*',lambda route:route.abort())
    t.set_default_timeout(9000)
    t.goto(url)
    checks(t,'open'+str(w))
    t.locator('.tags button').nth(3).click()
    assert t.locator('#selectedWord').inner_text().endswith('ataiin')
    checks(t,'word'+str(w),False)
    t.locator('#wholePage').click();t.locator('#zoomIn').click();t.locator('#zoomOut').click()
    t.fill('#query','okeodaly');t.keyboard.press('Enter')
    assert t.locator('mark').count()>=1
    print(w,'search',t.locator('#status').inner_text(),flush=True)
    t.locator('#nextRes').click()
    t.locator('#prevRes').click()
    t.fill('#query','f73v.5');t.keyboard.press('Enter')
    assert t.locator('#line').input_value()=='f73v.5'
    t.fill('#query','f69v.27');t.keyboard.press('Enter')
    t.locator('#more summary').click()
    assert 'okead' in t.locator('#more').inner_text() and 'Столфи' in t.locator('#more').inner_text()
    t.fill('#query','f112r.45');t.keyboard.press('Enter')
    t.wait_for_selector('#more[open]')
    assert 'f112r.46' in t.locator('#more').inner_text()
    t.locator('#page').select_option('fRos')
    assert t.locator('#line').input_value()=='fRos.1'
    t.locator('#page').select_option('f89v2')
    t.locator('#line').select_option('f89v2.26')
    assert t.locator('#text-panel .line.alt span').inner_text()=='?ds??o'
    for locus in ['f70v2.22','f72v3.9','f72v3.17','f73r.32','f72r1.4']:
        t.fill('#query',locus);t.keyboard.press('Enter')
        t.wait_for_selector('.labelpic')
        assert t.locator('.labelpic a').get_attribute('href').endswith('#label/'+locus)
        t.locator('.tags button').last.click()
        assert t.locator('#selectedWord').inner_text()
        checks(t,'upright'+locus+str(w),locus=='f70v2.22')
    for locus in ['f67r2.22','f67v1.19','f68r3.7','f67r1.18','f68r3.1']:
        t.fill('#query',locus);t.keyboard.press('Enter')
        if locus!='f68r3.1':
            t.wait_for_selector('#reading-window img')
            assert 'Вся надпись' in t.locator('#reading-window').inner_text()
        t.locator('.tags button').nth(19 if locus=='f68r3.1' else 0).click()
        t.wait_for_selector('#reading-window img')
        assert t.locator('#reading-window img').evaluate('el=>el.style.transform').startswith('scale(')
        assert 'Группа' in t.locator('#reading-window').inner_text()
        link=t.locator('#seven-place').get_attribute('href')
        assert link.endswith({'f67r2.22':'#page/f67r2.22','f67v1.19':'#rays/19','f68r3.1':'#stars/f68r3.1/20'}.get(locus,'#stars/'+locus+'/1')),link
        checks(t,'fragment'+locus+str(w),True)
        t.locator('#thisLine').click()
    assert t.evaluate('R.filter(r=>r[4]).length')==5088
    assert t.evaluate('R.flatMap(r=>r[5]).filter(w=>w[2]).length')==37976
    assert t.evaluate('D.rows.filter(r=>r[4]).length')==5058
    assert t.evaluate('R[byId.get("f57v.3")][5].filter(w=>w[2]).length')==68
    assert t.evaluate('R[byId.get("f70v2.21")][5][1][2]')==[1106,1213,1246,1373]
    assert t.evaluate('R[byId.get("f66r.38")][4]')==[314,1846,376,1908]
    print(w,'new total',t.evaluate('[R.filter(r=>r[4]).length,R.flatMap(r=>r[5]).filter(w=>w[2]).length]'),flush=True)
    t.locator('nav [data-tab="margin"]').click();t.wait_for_selector('#wresult')
    checks(t,'owner'+str(w))
    t.locator('#editionOwner [value="number"]').click()
    checks(t,'number'+str(w))
    t.locator('#editionOwner [value="yale"]').click()
    checks(t,'ownerYale'+str(w),False)
    t.locator('#editionOwner [value="colour"]').click()
    checks(t,'colour'+str(w),False)
    assert t.locator('#wresult').inner_text()=='rpium'
    t.locator('#firstSetup [value="open"]').click()
    assert t.locator('#matchesFirst').inner_text()=='apium, opium'
    for mode,word in [('a','apium'),('o','opium')]:
        t.locator('#firstSetup [value="'+mode+'"]').click()
        assert t.locator('#wresult').inner_text()==word
    assert t.locator('.wfacts b').nth(1).inner_text()=='n?bx'
    t.locator('#carry').select_option('line')
    assert t.locator('.wfacts b').nth(1).inner_text()=='r?fb'
    t.evaluate("window.scrollTo(0,document.querySelector('#firstSetup').getBoundingClientRect().y+scrollY-20)")
    checks(t,'wheel'+str(w))
    t.locator('nav [data-tab="months"]').click();t.wait_for_selector('.month-ul')
    checks(t,'months'+str(w));t.locator('.month-ul a').last.click()
    t.wait_for_function("""document.querySelector('.inscription')?.textContent==='decebre'""")
    t.locator('.month-ul a').nth(1).click()
    t.locator('details summary').first.click()
    t.evaluate("window.scrollTo(0,document.querySelector('summary').getBoundingClientRect().y+scrollY-20)")
    checks(t,'april'+str(w))
    t.locator('nav [data-tab="notes"]').click();t.wait_for_selector('.shortnote')
    checks(t,'notes'+str(w))
    assert 'sodermusdel' in t.locator('#brOut').inner_text()
    t.select_option('#brIns','none')
    assert '55' in t.locator('#brCount').inner_text()
    t.select_option('#brK','0')
    t.select_option('#brS','9')
    assert 'dermusdel' in t.locator('#brOut').inner_text()
    t.select_option('#brName','dermussdel')
    assert '66' in t.locator('#brCount').inner_text()
    t.select_option('#brIns','a')
    assert 'sodermussdel' in t.locator('#brOut').inner_text()
    t.locator('#brOut').scroll_into_view_if_needed()
    checks(t,'two'+str(w))
    t.locator('details summary').first.click()
    checks(t,'additions'+str(w),False)
    assert t.locator('details tbody tr').count()==6
    t.locator('#msi summary').click()
    t.wait_for_selector('#camera')
    t.evaluate("window.scrollTo(0,document.querySelector('#msi').getBoundingClientRect().y+scrollY-10)")
    checks(t,'camera'+str(w))
    assert t.locator('.msbox').count()==4
    t.locator('#camera [value="1"]').click()
    checks(t,'camera2'+str(w),False)
    t.locator('details summary').last.click()
    t.evaluate("window.scrollTo(0,document.querySelector('img[alt*=поднятое]').getBoundingClientRect().y+scrollY-220)")
    checks(t,'raised'+str(w))
    t.locator('.shortnote').scroll_into_view_if_needed()
    checks(t,'lower'+str(w))
    t.locator('nav [data-tab="key"]').click();t.wait_for_selector('#keyset')
    t.evaluate('window.scrollTo(0,0)')
    checks(t,'key'+str(w))
    assert t.locator('.heat .yes').count()==10
    t.locator('#edition [value=ZL]').click();assert t.locator('.heat .yes').count()==8
    t.locator('#keyset').select_option('24')
    t.locator('#edition [value=IT]').click()
    assert t.locator('.heat .yes').count()==11
    t.locator('#target').select_option('may')
    t.locator('#diagram').select_option('f72r1')
    t.locator('.heat .no a').last.click()
    t.wait_for_selector('#keyset')
    t.locator('nav [data-tab="leaf"]').click();t.wait_for_selector('#var')
    checks(t,'leaf'+str(w))
    assert t.locator('.result').first.inner_text()=='SCORPIUS'
    t.locator('#var [value=IT]').click()
    assert t.locator('.result').first.inner_text()=='CORPIUS'
    assert t.locator('.result').last.inner_text()=='SARITARIUS'
    t.locator('nav [data-tab="circle"]').click();t.wait_for_selector('#flip')
    checks(t,'circ'+str(w))
    t.locator('#flip').click();t.locator('#left').click();t.locator('#right').click()
    t.locator('details summary').first.click()
    t.locator('.lenses').scroll_into_view_if_needed()
    t.evaluate("window.scrollTo(0,document.querySelector('.lenses').getBoundingClientRect().y+scrollY-10)")
    checks(t,'lenses'+str(w))
    assert t.locator('.lenses figure').count()==5
    assert '73 / 81' in t.locator('.lenses').inner_text()
    t.locator('details summary').last.click()
    assert t.locator('details tbody tr').count()==28
    t.locator('nav [data-tab="work"]').click();t.wait_for_selector('#loadTable')
    checks(t,'work'+str(w))
    assert t.locator('#loadTable option').count()==293
    assert 'aydeptab' in t.locator('#output').inner_text()
    t.fill('#whatWord','aberil');t.keyboard.press('Enter')
    assert 'f71r.12' in t.locator('#trials').inner_text()
    t.locator('#tryPage').select_option('f69v')
    t.locator('#tryLine').select_option('f69v.14')
    t.fill('#replaceMap','o=о k=к e=е d=д')
    assert 'океод' in t.locator('#output').inner_text()
    t.locator('#rev').check()
    assert 'дое ко'.replace(' ','') in t.locator('#output').inner_text()
    t.locator('#forward').click()
    assert t.locator('#replaceMap').input_value().startswith('o=о')
    t.fill('#replaceMap','o=о o=к')
    assert 'дважды' in t.locator('#output').inner_text()
    t.locator('#loadTable').select_option('291')
    assert not t.locator('#rev').is_checked()
    t.locator('#resetMap').click()
    t.locator('nav [data-tab="numbers"]').click();t.wait_for_selector('#qlist')
    assert t.locator('#qlist button').count()==17
    checks(t,'quires'+str(w))
    for i in [*range(1,12),13,14,15,17,19,20]:
        t.locator('#qlist button').nth([*range(1,12),13,14,15,17,19,20].index(i)).click()
        assert t.locator('#qlist [aria-pressed=true]').inner_text()==str(i)
        checks(t,'q'+str(i)+'_'+str(w),i in (5,17))
    t.locator('#compareQ').click()
    assert '#numbers/f102v1' in t.url
    t.locator('.backq summary').first.click()
    t.wait_for_selector('.backq[open] .crop')
    checks(t,'recto'+str(w),False)
    test_traces(t,w)
    t.locator('nav [data-tab="about"]').click();t.wait_for_selector('.prose')
    checks(t,'about'+str(w),False)
    assert not errors,errors
    print(w,'OK',flush=True)
    t.close()
def test_traces(t,w):
    t.locator('nav [data-tab="traces"]').click();t.wait_for_selector('.t-pairs')
    assert t.locator('.t-pairs img').count()==6
    checks(t,'pair'+str(w))
    t.locator('a[href="#traces/cards/S97/yes"]').click()
    t.wait_for_selector('#trContext')
    assert 'choiin' in t.locator('#trContext').inner_text()
    checks(t,'card'+str(w))
    t.locator('#trSet').select_option('hits')
    assert t.locator('#trId').input_value()=='S97'
    assert t.locator('#trId option').count()==t.evaluate('new Set(D.traces.hits.map(v=>v.card)).size')
    t.locator('#forward').click()
    assert not t.locator('#trContext').count()
    assert t.locator('#trId').input_value()=='S47'
    t.locator('#trOpen').click()
    assert 'qokchor' in t.locator('#trContext').inner_text()
    t.locator('#trSet').select_option('s')
    assert 'scaleX(-1)' in t.locator('.crop.reflect img').evaluate('el=>el.style.transform')
    checks(t,'hide'+str(w))
    t.locator('#trId').select_option('S118')
    t.locator('#trOpen').click();checks(t,'extra'+str(w),False)
    t.locator('#trSet').select_option('f')
    t.locator('#trId').select_option('F14')
    t.locator('#trOpen').click()
    assert 'olkar' in t.locator('#trContext').inner_text()
    checks(t,'false'+str(w),False)
    t.locator('a[href="#traces/arc/14"]').click()
    t.wait_for_selector('#trArc')
    assert t.locator('#trArc option').count()==61
    checks(t,'hooks'+str(w))
    t.locator('#trArc').select_option('29')
    assert '48,64' in t.locator('.t-hooks').inner_text()
    checks(t,'rotate'+str(w))
    t.locator('#back').click();assert t.locator('#trArc').input_value()=='28'
    assert t.evaluate("""()=>Object.values(D.traces).slice(0,3).flat().every(r=>fpic(1006000+(+r.page))?.[0])""")
if __name__=='__main__':
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(exe[-1]) if exe else None)
        for w in [1390,390]:run(w)
        browser.close()
