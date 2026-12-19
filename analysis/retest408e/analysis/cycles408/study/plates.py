"""Offline browser contact sheets for the illustrated atlas. The source scans are read only."""
from locations import read_views,source,pg,HERE,SIG,read
import json
from hashlib import sha256
from pathlib import Path
from math import ceil
import core
folder=HERE/'plates'
# Additional photo views used in "Повторы". Width refers to source pixels.
DETAILS={
'f70v2.21':(200,1189,1246,56,271),
'f71v.1':(203,871,2145,149,348),
'f72r1.1':(203,3911,811,-47,306)}
def series():
    raw=read_views()
    cal=core.read('calendar_readings.tsv')
    figures={r['page']:tuple(int(r[c]) if c else 0 for c in ('image','center_x','center_y',None,'width')) for r in cal}
    for p in SIG:yield p,5,540,216,{a:q[:5] for a,q in raw.items() if pg(a)==p}
    yield 'diagrams',4,280,280,figures
    yield 'details',3,540,216,DETAILS
def addresses():
    slot={};size={}
    for p,n,w,h,regions in series():
        size[p]=[n,ceil(len(regions)/n),w,h]
        for j,k in enumerate(regions):
            assert k not in slot
            slot[k]=[p,j%n,j//n]
    return size,slot
def fingerprint():
    return sha256((HERE/'zodiac_windows.tsv').read_bytes()+(HERE.parent/'calendar_readings.tsv').read_bytes()+json.dumps(DETAILS).encode()).hexdigest()
def render():
    from playwright.sync_api import sync_playwright
    from tempfile import TemporaryDirectory
    folder.mkdir(exist_ok=True)
    data,_=source()
    cache=Path.home()/'.cache/ms-playwright'
    exe=sorted(cache.glob('chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell'))
    with sync_playwright() as pw,TemporaryDirectory() as tmp:
        browser=pw.chromium.launch(executable_path=str(exe[-1]) if exe else None)
        for p,n,w,h,regions in series():
            t=browser.new_page(viewport=dict(width=w*n,height=h*ceil(len(regions)/n)))
            t.route('http://**/*',lambda route:route.abort())
            t.route('https://**/*',lambda route:route.abort())
            body=f'''<!doctype html><meta charset="utf-8"><style>body{{margin:0;display:grid;grid-template-columns:repeat({n},{w}px)}}section{{height:{h}px;position:relative;overflow:hidden}}
            img{{position:absolute;left:50%;top:50%;transform-origin:0 0}}</style><body>'''
            for a,(num,x,y,theta,span) in regions.items():
                link,w0,h0,url=data['files'][str(1006000+num)]
                filename=(HERE.parent/link).resolve().as_uri()
                body+=f'''<section><img width="{w0}" alt="{a}" style="transform:scale({w/span}) rotate({theta}deg) translate(-{x}px,-{y}px)" src="{filename}"></section>'''
            path=Path(tmp)/(p+'.html')
            path.write_text(body)
            t.goto(path.as_uri())
            t.evaluate('Promise.all([...document.images].map(img=>img.decode()))')
            t.screenshot(path=str(folder/(p+'.jpg')),quality=91,animations='disabled')
            t.close()
            print(p,len(regions),flush=True)
        browser.close()
    (folder/'geometry.txt').write_text(fingerprint()+'\n')
if __name__=='__main__':render()
