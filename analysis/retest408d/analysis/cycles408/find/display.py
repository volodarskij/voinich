"""Contact sheet of source files for a shuffled review. Network disabled."""
from order import *
from playwright.sync_api import sync_playwright
from tempfile import TemporaryDirectory
import sys
exe=sorted((Path.home()/'.cache/ms-playwright').glob('chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell'))
images={int(r['image'])-1006000:B/r['path'] for r in read('images.tsv')}
def view(items,t,save,w=186,h=186,s=6):
    t.set_viewport_size(dict(width=w*s,height=h*((len(items)+s-1)//s)))
    body='<body style="margin:0;display:flex;flex-wrap:wrap;font-family:monospace;font-size:13px">'
    for r in items:
        p=images[int(r['page'])]
        x,y,a=[float(r[k]) for k in ('cx','cy','clockwise')]
        z=min(w,h)/float(r['span'])
        mirror='scaleX(-1)' if r['mirror']=='1' else ''
        body+=f'<div style="position:relative;overflow:hidden;width:{w}px;height:{h}px"><img style="position:absolute;top:50%;left:50%;transform-origin:0 0;transform:scale({z}) {mirror} rotate({a}deg) translate({-x}px,{-y}px)" src="{p.resolve().as_uri()}"><b style="position:relative;background:white">{r["id"]} {r["kind"]}</b></div>'
    with TemporaryDirectory() as d:
        tmp=Path(d)/'view.html';tmp.write_text(body+'</body>')
        t.goto(tmp.as_uri());t.evaluate('Promise.all([...document.images].map(img=>img.decode()))')
        t.screenshot(path=save,quality=95)
if __name__=='__main__':
    items=rows('slots');start=int(sys.argv[1]) if len(sys.argv)>1 else 1
    end=int(sys.argv[2]) if len(sys.argv)>2 else len(items)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(exe[-1]) if exe else None)
        t=browser.new_page(locale='ru-RU')
        t.route('http://**/*',lambda route:route.abort())
        t.route('https://**/*',lambda route:route.abort())
        for i in range(start,end+1,30):
            view(items[i-1:min(i+29,end)],t,'/tmp/plates408_%03d.jpg'%i)
            print(i,flush=True)
        t.close();browser.close()
