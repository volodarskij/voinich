from playwright.sync_api import sync_playwright
from source import *
out=B/'end/blind'
out.mkdir(exist_ok=True)
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 page=b.new_page(viewport={'width':160,'height':150})
 page.goto(sorted((B/'ms').glob('*17r*.jpg'))[-1].as_uri())
 page.locator('img').click(position={'x':40,'y':40})
 for d in load(B/'end/key.tsv'):
    x,y=int(d['u'])-80,int(d['v'])-75
    page.evaluate(f'window.scrollTo({x},{y})')
    page.wait_for_timeout(55)
    box=page.locator('img').bounding_box()
    assert box['x']==-x and box['y']==-y and box['width']==6132
    page.screenshot(path=str(out/(d['id']+'.png')))
 b.close()
