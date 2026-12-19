"""Inspect the recorded windows on the original pages, with values hidden."""
from ovals import *
from math import cos,sin,radians
import csv
def physical(item,x,y,d):
    pic,u,v,theta,w=item[-5:]
    k=w/294;cs=cos(radians(theta))*k;sn=sin(radians(theta))*k
    return (pic,u+(x-150)*cs+(y-66)*sn,v+(y-66)*cs-(x-150)*sn,theta,d*k)
def points(filename='manual'):
    a=lookup()
    with (T/(filename+'.csv')).open() as fp:
        for i,r in enumerate(csv.DictReader(fp)):
            assert int(r['n'])==i+1
            q=[float(r[k]) for k in ('x','y','size')]
            if min(q)>0:yield i+1,physical(a[i],*q),q
def page(filename,mode):
    photos={int(r['image'])-1006000:B/r['path'] for r in read('images.tsv')}
    parts=[];nums=lookup()
    for n,(pic,x,y,theta,d),_ in points(filename):
        z=44/d
        if mode=='wide':z=23/d
        num=nums[n-1]
        extra='' if num[5]==1 else f'<small>{num[4]}/{num[5]}</small>'
        parts.append(f'<div class="tile"><img src="{photos[pic].resolve().as_uri()}" style="transform:scale({z}) rotate({theta}deg) translate({-x}px,{-y}px)"><b>{n}</b>{extra}<div class="circle"></div></div>')
    return """<meta charset=utf-8><style>body{display:flex;flex-wrap:wrap;margin:0;padding:0 0 1100px}
.tile{width:181px;height:120px;position:relative;overflow:hidden}
img{position:absolute;top:50%;left:50%;transform-origin:0 0}
.circle{box-sizing:border-box;position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);border:1px solid #006cb566;border-radius:22%;width:44px;height:44px}
b,small{position:absolute;top:0;left:1px;color:#213b57;background:#fff;font:700 13px system-ui;padding:1px 3px}
small{left:auto;right:2px;color:#8c3600}</style>""" .replace('44px','23px' if mode=='wide' else '44px') + ''.join(parts)
if __name__=='__main__':
    from playwright.sync_api import sync_playwright
    import tempfile
    file=sys.argv[1]
    exe=sorted((Path.home()/'.cache/ms-playwright').glob('chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell'))[-1]
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/'proof.html'
        browser=pw.chromium.launch(executable_path=str(exe))
        t=browser.new_page(viewport=dict(width=1086,height=1100))
        t.route('http://**/*',lambda r:r.abort());t.route('https://**/*',lambda r:r.abort())
        for mode in ('zoom','wide'):
            f.write_text(page(file,mode))
            t.goto(f.as_uri());t.evaluate('Promise.all([...document.images].map(img=>img.decode()))')
            k=t.locator('.tile').count()
            for start in range(0,k,54):
                t.evaluate('window.scrollTo(0,'+str(120*(start//6))+')')
                t.screenshot(path='/tmp/oval408_'+mode+file+str(1+start)+'.jpg',clip=dict(x=0,y=0,width=1086,height=min(9,(k-start+5)//6)*120),quality=97)
        browser.close()
