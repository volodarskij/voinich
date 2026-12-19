"""A printable blind sheet of four readings on thirteen pages, key on page two."""
from catalog import *
import html,sys
VOC=('daiin','cheody','sheody','chedy')
DIR=BASE/'plate'
def arrangement():
    first={}
    for t in read(OUT/'word_boxes.tsv'):
        if t['main']=='1':first.setdefault((t['p'],t['eva']),t)
    ps=sorted(set(p for p,v in first)-{'f65v'},key=lambda s:hashlib.sha256(('f65v.20261215.'+s).encode()).hexdigest())
    assert len(ps)==12
    return {a:[first[p,v]for v in VOC]for a,p in zip('XABCDEFGHIJKL',['f65v']+ps)}
def plan():
    rows=[]
    for code,items in arrangement().items():
        for j,t in enumerate(items):
            x,y,X,Y=ibox(t['box']);p=t['p']
            b=region(p,(x+X)//2,(y+Y)//2,240,102)
            assert b[0]<=x and b[1]<=y and b[2]>=X and b[3]>=Y
            rows.append(dict(id=code+str(j),panel=code,**t,area=boxstr(b),url=url(p,b)))
    write(OUT/'plate.tsv',rows)
    return rows
def photos():
    from obtain import one,ThreadPoolExecutor
    Q=plan()
    with ThreadPoolExecutor(max_workers=4)as pool:
        out=list(pool.map(one,[(DIR/(r['id']+'.jpg'),r['url'],240,102,None)for r in Q]))
    assert all(v=='ok'for n,v in out),[(n,v)for n,v in out if v!='ok']
    verify(Q)
def verify(Q):
    rows=[]
    for t in Q:
        f=DIR/(t['id']+'.jpg')
        with Image.open(f)as im:assert im.size==(240,102)
        rows.append(dict(id=t['id'],sha256=sha(f),url=t['url']))
    write(OUT/'plate_images.tsv',rows)
def render():
    Q=plan();verify(Q)
    rows='';key=''
    rank={(a['p'],a['first']):a['rank'] for a in read(OUT/'word_pages.tsv')if a['mode']=='grid'}
    for code,items in arrangement().items():
        p=items[0]['p'];obs=fol(p);h=obs['hand']
        imgs=''.join(f'<td><img width="240" height="102" src="{code}{j}.jpg" alt="{code} {r["eva"]}"></td>'for j,r in enumerate(items))
        rows+=f'<tr class="row{code}"><th>{code}</th>{imgs}</tr>'
        ids=[t for t in Q if t['panel']==code]
        links=''.join(f'<td><a href="{t["url"]}">{t["word"].split(".",1)[1]}</a></td>' for t in ids)
        key+=f'<tr class="h{h}"><th>{code}</th><td><a href="{url(p)}">{p}</a></td><td>{h}</td><td>{obs["bifolio"]}</td>{links}<td>{rank.get((p,"1"),"—")}</td><td>{rank.get((p,"0"),"—")}</td></tr>'
    code=(DIR/'form.html').read_text().replace('<!--ROWS-->',rows).replace('<!--KEY-->',key)
    (DIR/'index.html').write_text(code)
def pdf():
    import tempfile,shutil,os
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory() as home,sync_playwright() as api:
        browser=api.chromium.launch(executable_path=shutil.which('chromium'),env={**os.environ,'XDG_CONFIG_HOME':home+'/config','XDG_CACHE_HOME':home+'/cache'},headless=True,args=['--disable-background-networking','--host-resolver-rules=MAP * ~NOTFOUND'])
        page=browser.new_page(offline=True)
        page.goto((DIR/'index.html').as_uri())
        page.wait_for_function('document.images.length===52 && Array.from(document.images).every(i=>i.complete && i.naturalWidth===240)')
        print(page.evaluate("Array.from(document.querySelectorAll('section')).map(a=>[a.clientHeight,a.scrollHeight])"))
        page.pdf(path=str(ROOT/'Войнич_четыре_слова.pdf'),print_background=True,prefer_css_page_size=True)
        browser.close()
if __name__=='__main__':
    if '--get' in sys.argv:photos()
    else:
        render()
        if '--pdf' in sys.argv:pdf()
