"""Create a searchable PDF of the illustrated document in a local browser.
The page windows, including crop boundaries and rotations, are rendered in
Chromium for print. The original source files are never modified.
"""
from pathlib import Path
from playwright.sync_api import sync_playwright
import base64,sys
B=Path(__file__).resolve().parent
cache=Path.home()/'.cache/ms-playwright'
exe=sorted(cache.glob('chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell'))
def build():
    mode='final' if '--pdf' in sys.argv else 'proof'
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(exe[-1]) if exe else None)
        page=browser.new_page(viewport=dict(width=1020,height=1240),device_scale_factor=(2.25 if mode=='final' else 1))
        page.on('pageerror',lambda e: print(e,flush=True))
        page.route('http://**/*',lambda route:route.abort())
        page.route('https://**/*',lambda route:route.abort())
        page.goto((B/'book.html').as_uri()+'?proof')
        page.emulate_media(media='print')
        page.evaluate('document.fonts.ready')
        sizes=page.evaluate('inspect()')
        print('gap to footer and overflow',sizes,flush=True)
        if mode=='final':assert all(d>=7 and not bad for p,d,bad in sizes)
        for i in range(len(sizes)):
            chosen=[int(x) for x in sys.argv[1:] if x.isdigit()]
            if mode=='proof' and chosen and i+1 not in chosen:continue
            page.evaluate('(i)=>loadSheet(i)',i)
            a=page.locator('article').nth(i)
            if mode=='proof':
                a.screenshot(path='/tmp/brief408_'+str(i+1)+'.jpg',type='jpeg',quality=84)
            else:
                frames=a.locator('.frame')
                for j in range(frames.count()):
                    f=frames.nth(j)
                    b=f.screenshot(type='jpeg',quality=96,scale='device')
                    data='data:image/jpeg;base64,'+base64.b64encode(b).decode()
                    f.evaluate("""async (box,src)=>{const prev=box.firstChild;const next=new Image();next.src=src;next.alt=prev.alt;next.className='flat';await next.decode();prev.replaceWith(next)}""",data)
            print('rendered',i+1,flush=True)
        if mode=='final':
            assert not page.locator('img[data-src]').count()
            assert sizes==page.evaluate('inspect()')
            page.pdf(path=B.parents[1]/'Войнич_чтение.pdf',format='A4',print_background=True,prefer_css_page_size=True,tagged=True,outline=True)
        browser.close()
if __name__=='__main__':build()
