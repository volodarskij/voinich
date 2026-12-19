from pathlib import Path
from playwright.sync_api import sync_playwright
cache=Path.home()/'.cache/ms-playwright'
exe=sorted(cache.glob('chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell'))[-1]
def view(items,b,w,h,s):
 t=b.new_page(viewport=dict(width=w*s,height=h*((len(items)+s-1)//s)))
 tmp=Path('/home/codex/projects/voinich/analysis/retest408e/browser-tmp/current-view408-panels-1612.html')
 body='<body style="margin:0;display:flex;flex-wrap:wrap">'
 for id,x,y,angle,z,cap in items:
  p=photos[id]
  body+=f'<div style="position:relative;overflow:hidden;width:{w}px;height:{h}px"><img style="position:absolute;top:50%;left:50%;transform-origin:0 0;transform:scale({z}) rotate({angle}deg) translate({-x}px,{-y}px)" src="{p.resolve().as_uri()}"><b style="position:relative;background:white">{cap}</b></div>'
 tmp.write_text(body)
 t.goto(tmp.as_uri());t.evaluate('Promise.all([...document.images].map(img=>img.decode()))')
 t.screenshot(path=f'/home/codex/projects/voinich/analysis/retest408e/browser-tmp/sheet408_p{w}.jpg',quality=95)
 t.close()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=str(exe))
 import sys
 sys.path.insert(0,'analysis/cycles408')
 from core import *

 photos={int(r['image'])-1006000:B/r['path'] for r in read('images.tsv')}
 view([(277,770,570,0,2.1,'f116v'),(256,1080,2055,0,1.9,'f104r'),(217,1540,2855,0,1.6,'f79v'),(210,686,2926,0,1.4,'f76r')],b,642,216,2)
 view([(277,1340,404,0,.49,'f116v'),(82,1680,3030,0,1.4,'f4r'),(171,810,728,0,.59,'f49v')],b,665,402,2)
 view([(int(next(r['image'] for r in read('images.tsv') if pg in r['pages'].split()))-1006000,float(x),float(y),0,129/float(size),w) for pg,w,idx,h,x,y,size,base in (r.values() for r in read("end_centers.tsv"))],b,240,216,4)
 b.close()
