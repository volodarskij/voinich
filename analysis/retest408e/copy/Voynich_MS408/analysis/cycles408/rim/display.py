"""Photographic windows along tangent directions. Unmodified image resource."""
from pathlib import Path
import tempfile,sys
from playwright.sync_api import sync_playwright
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent))
from core import read,B
exe=sorted((Path.home()/'.cache/ms-playwright').glob('chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell'))
files={int(r['image'])-1006000:B/r['path'] for r in read('images.tsv')}
def view(t,items,w,h,n,out):
    t.set_viewport_size(dict(width=w*n,height=h*((len(items)+n-1)//n)))
    t.route('http://**/*',lambda route:route.abort())
    t.route('https://**/*',lambda route:route.abort())
    body='<body style="margin:0;display:grid;grid-template-columns:repeat('+str(n)+',1fr);font-family:monospace;font-size:13px">'
    for idx,pg,x,y,a,scale in items:
        p=files[int(pg)].resolve()
        body+=f'<div style="position:relative;overflow:hidden;width:{w}px;height:{h}px"><img style="position:absolute;top:50%;left:50%;transform-origin:0 0;transform:scale({scale}) rotate({a}deg) translate({-float(x)}px,{-float(y)}px)" src="{p.as_uri()}"><b style="position:absolute;top:0;left:2px;background:white">{idx}</b></div>'
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'view.html';path.write_text(body+'</body>')
        t.goto(path.as_uri());t.evaluate('Promise.all([...document.images].map(img=>img.decode()))')
        t.screenshot(path='/tmp/rim408_'+out+'.jpg',quality=96)
def run(fn):
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(exe[-1]) if exe else None)
        t=browser.new_page(locale='ru-RU');fn(t);t.close();browser.close()
def show(t):
    a=[list(r.values())[:6] for r in read('rim/windows.tsv')]
    for j in (0,10):view(t,a[j:j+10],710,190,2,str(j+1))
if __name__=='__main__':run(show)
