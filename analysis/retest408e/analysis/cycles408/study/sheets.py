"""Render local review sheets for inspection only; no edits to historical scans."""
from windows import *
from html import escape
from playwright.sync_api import sync_playwright
import tempfile
def view(folder,targets):
    d,raw=source()
    rows={r['id']:r for r in read('zodiac_windows.tsv')}
    pages=list(SIG)
    cache=Path.home()/'.cache/ms-playwright'
    exe=sorted(cache.glob('chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell'))
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(exe[-1]) if exe else None)
        for page in pages:
            if targets and page not in targets:continue
            entries=[r for r in raw if pg(r[0])==page]
            w,h=300,138
            k=5;n=(len(entries)+k-1)//k
            t=browser.new_page(viewport=dict(width=w*k,height=n*h))
            t.route('http://**/*',lambda route:route.abort())
            t.route('https://**/*',lambda route:route.abort())
            body=f'''<meta charset="utf-8"><style>body{{margin:0;display:grid;grid-template-columns:repeat({k},{w}px)}}section{{height:{h-20}px;position:relative;overflow:hidden}}
            img{{position:absolute;left:50%;top:50%;transform-origin:0 0}}header{{box-sizing:border-box;height:20px;overflow:hidden;padding:0 4px;line-height:20px;background:#1d3331;color:#ffffff;font:13px/20px monospace;white-space:nowrap}}b{{color:#f5dc82}}</style><body>'''
            for a,typ,z,i,box,words in entries:
                u=rows[a];key=str(1006000+int(u['image']))
                link,w0,h0,url=d['files'][key];filename=(HERE.parent/link).resolve().as_uri()
                title=escape(z if z==i else z+' / '+i)
                body+=f'''<div><header><b>{a.split('.')[1]}</b> {title}</header><section><img width="{w0}" style="transform:scale({w/int(u['width'])}) rotate({u['angle']}deg) translate(-{u['x']}px,-{u['y']}px)" src="{filename}"></section></div>'''
            temp=folder/(page+'.html')
            temp.write_text(body)
            t.goto(temp.as_uri());t.evaluate('Promise.all([...document.images].map(img=>img.decode()))')
            t.screenshot(path=str(folder/(page+'.jpg')),quality=91)
            print(page,flush=True)
            t.close()
        browser.close()
if __name__=='__main__':
    folder=Path(sys.argv[1]);folder.mkdir(exist_ok=True,parents=True)
    view(folder,sys.argv[2:])
