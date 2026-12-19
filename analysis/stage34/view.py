from playwright.sync_api import sync_playwright
from pathlib import Path
import sys
k,x,y,w,h,z=map(int,sys.argv[1:])
f=sorted((Path.cwd()/'ms').glob('*.jpg'))[k]
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 page=b.new_page(viewport={'width':w,'height':h})
 page.goto(f.as_uri())
 im=page.locator('img')
 if z:
    im.click(position={'x':40,'y':40})
    page.evaluate(f'window.scrollTo({x},{y})')
    page.wait_for_timeout(140)
 print(k,f.name[:30],im.bounding_box())
 page.screenshot(path=f'views/section{k}.png')
 b.close()
