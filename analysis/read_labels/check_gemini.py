"""Optional browser test with the project scan and 180 model settings."""
import csv, os, re, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
base = Path(__file__).resolve().parent
cache = Path.home()/'.cache/ms-playwright'
picked = sorted(cache.glob('chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell'))
exe = os.getenv('VOYNICH_BROWSER') or (str(picked[-1]) if picked else None)
root = Path(tempfile.mkdtemp(prefix='ms408-gemini-'))
print(root,flush=True)
rows = list(csv.DictReader((base/'historical.txt').open(),delimiter='\t'))
source = next(r for r in rows if r['sign']=='Gemini')
table = [''.join(v*int(n) for v,n in re.findall(r'(\w)(\d+)',source[k])) for k in ('egypt','ptolemy_web')]
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=exe)
    tab = browser.new_page(viewport={'width':1140,'height':920})
    errors = []
    tab.on('pageerror',lambda e: errors.append(str(e)))
    tab.on('request',lambda r: errors.append(r.url) if r.url.startswith(('http:','https:')) else None)
    tab.goto((base/'gemini.html').as_uri())
    assert tab.evaluate('Promise.all(Array.from(document.images, p=>p.decode())).then(()=>Array.from(document.images,p=>p.naturalWidth))')==[8865]*3
    tab.screenshot(path=root/'base.png',full_page=True)
    tab.locator('#expand').click()
    tab.locator('.spread').screenshot(path=root/'context.png')
    tab.locator('#expand').click()
    assert tab.evaluate('boards')==table
    for mode,T in enumerate(table):
        tab.locator('#mode').select_option(str(mode))
        for step in (8,-8,1):
            tab.locator('#step').select_option(str(step))
            actual = tab.evaluate("""()=>Array.from({length:30},(_,k)=>{
                const w=document.querySelector('#where');w.value=k+1;w.dispatchEvent(new Event('input'));
                const a=document.querySelector('.active'),b=document.querySelector('.active-b');
                return [a.dataset.body,b.dataset.body,document.querySelector('#status').textContent,
                        document.querySelector('#loss').textContent,document.querySelector('#counter').textContent];
            })""")
            for i,(a,b,when,loss,case) in enumerate(actual):
                assert a==T[i] and b==T[(i+step)%30] and (when=='Одна планета')==(a==b)
                assert 10<=int(re.search(r'(\d+) из 34',loss)[1])<=34 and case.startswith('Запись ')
    tab.locator('#plus').click()
    assert tab.locator('#where').input_value()=='1'
    tab.locator('#minus').click()
    assert tab.locator('#where').input_value()=='30'
    tab.locator('#reset').click()
    assert tab.locator('#where').input_value()=='9'
    for width in (960,820,737,698,530,360,320):
        tab.set_viewport_size({'width':width,'height':960})
        assert tab.evaluate('document.documentElement.scrollWidth <= innerWidth'),width
    tab.screenshot(path=root/'small.png',full_page=True)
    assert not errors,errors
    print('Gemini OK',flush=True)
    browser.close()
