"""Offline behaviour and geometry of the f57v photographic edition."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import sys,csv
H=Path(__file__).resolve().parent
exe=sorted((Path.home()/'.cache/ms-playwright').glob('chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell'))
root=H.parents[2]
url=(root/'Кольцо_57.html').as_uri()
def test(t,width):
    errors=[]
    t.on('pageerror',lambda e: (errors.append(e),print('page error',e,flush=True)))
    t.route('http://**/*',lambda route:route.abort())
    t.route('https://**/*',lambda route:route.abort())
    t.set_default_timeout(3900)
    t.goto(url)
    def snap(where,save=True):
        t.wait_for_function('Array.from(document.querySelectorAll("main img")).every(x=>x.complete && x.naturalWidth>0)')
        if save:t.screenshot(path='/tmp/dial408_'+where+str(width)+'.jpg',quality=87)
        assert not errors,(where,errors)
        dims=t.evaluate('''() => [document.documentElement.scrollWidth-innerWidth,...[...document.querySelectorAll('.crop')].map(e=>{let b=e.getBoundingClientRect();return b.width<20||b.height<10||!e.firstElementChild.style.transform?2:0})]''')
        assert dims[0]<=1 and not any(dims[1:]),(where,dims[:15])
    def jump(hash):
        t.evaluate('(u)=>{history.replaceState(null,"","#"+u);draw()}',hash)
    snap('start')
    for pos in range(1,69):
        jump('sign/'+str(pos))
        assert t.locator('.card.focus').get_attribute('data-pos')==str(pos)
        assert t.locator('.card').count()==4
        if pos in (8,10,17):snap('col'+str(pos))
    jump('sign/8')
    t.keyboard.press('ArrowDown');t.wait_for_selector('.card.focus[data-pos="25"]')
    t.keyboard.press('ArrowLeft');t.wait_for_selector('.card.focus[data-pos="24"]')
    t.evaluate('''()=>{const r=by('circle').getBoundingClientRect(),c=D.cards[43],[x,y]=trig(c.mid,920);by('circle').dispatchEvent(new MouseEvent('click',{clientX:r.left+(x-431)*r.width/2590,clientY:r.top+(y-163)*r.height/2590}))}''')
    t.wait_for_selector('.card.focus[data-pos="44"]')
    jump('rows')
    assert t.locator('.line a').count()==68 and t.locator('a.wrong').count()==5 and t.locator('a.unknown').count()==1
    snap('rows')
    for k in (3,1,2,0):t.select_option('#edition',str(k));assert t.locator('.line a').count()==68
    jump('rows/9')
    assert t.locator('.line a').count()==67
    snap('mask')
    t.locator('button.solid.reveal').click()
    assert 'Большинство ошиблось' in t.locator('#game').inner_text()
    t.select_option('#guess-pos','3');t.wait_for_selector('.line .reveal')
    t.locator('.line .reveal').click()
    assert 'двоякая' in t.locator('#game').inner_text()
    jump('period')
    for s in ('ZL','IT','U','V','GC','RF','photo'):
        t.select_option('#source',s)
        t.locator('[data-lag="1"]').click()
        t.locator('#plus').click()
        assert t.input_value('#lag')=='2'
        t.locator('#jump').click()
        assert t.input_value('#lag')==('34' if s=='photo' else '17')
        if s in ('ZL','photo'):snap('period'+s)
        if s in ('ZL','IT','U','V'):
            assert t.evaluate('document.querySelectorAll(".yes").length===Number(best(mode).equal)')
    jump('dial');snap('dial')
    data=list(csv.DictReader((H/'rays57.tsv').open(),delimiter='\t'))
    for i,where in enumerate(('0','10','14')):
        t.select_option('#grid-choice',str(i))
        match=[r for r in data if r['method'] in ('equal','double') and r['position']==where]
        vals=t.evaluate('rays(D.grids[layout],0).map(t=>[t.z.pos,t.tick,t.error,t.th])')
        assert len(match)==len(vals)
        for k,r in zip(vals,match):
            assert k[:2]==[int(r['number']),int(r['tick'])]
            assert abs(k[2]-float(r['error']))<3e-6 and abs(k[3]-float(r['ray']))<3e-6,(k,r)
        t.locator('#maxhits').click()
        assert t.evaluate('Number(by("stat").querySelector("strong").textContent.split(" ")[0])===Number(D.grids[layout].exact)')
        t.locator('#plus').click();t.locator('#minerr').click()
        assert t.input_value('#phase')=='0'
    t.locator('#lines').uncheck()
    assert t.locator('#circle g path').count()==72
    for hash in ['light','light/gap','mark','about']:
        jump(hash);snap(hash.replace('/','_'))
        if hash.startswith('light'):
            t.locator('#recto').click()
            assert t.input_value('#mix')=='100'
            t.locator('#verso').click()
            assert t.input_value('#mix')=='0'
    print('All f57v modes OK at',width,flush=True)
if __name__=='__main__':
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(exe[-1]) if exe else None)
        for width in ([int(x) for x in sys.argv[1:]] or [1370,390]):
            t=browser.new_page(viewport=dict(width=width,height=895),locale='ru-RU')
            test(t,width);t.close()
        browser.close()
