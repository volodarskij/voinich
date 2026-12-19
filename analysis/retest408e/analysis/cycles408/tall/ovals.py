"""Locate before-l controls and blind the primary labels during centre selection."""
from sample import *
from random import Random
def lookup():
    labels=read('study/zodiac_groups.tsv')
    aligned={(r['locus'],int(r['ZL_group']),r['EVA']) for r in read('aligned_words.tsv')}
    z=data('ZL');it=data('IT')
    strip=lambda s:s.replace('.','').replace(',','')
    target=[]
    for r in labels:
        w=r['EVA'];k=r['id'];j=int(r['group'])
        a=strip(z[k][2]);b=strip(it.get(k,('','',''))[2])
        same=(k,j,w) in aligned
        prev=sum(len(t['EVA']) for t in labels if t['id']==k and int(t['group'])<j)
        cuts=list(re.finditer('[ao]l',w))
        for order,m in enumerate(cuts,1):
            t=prev+m.start()
            assert a[t:t+2] in (m[0],'?l'),(a,w,t,m,k)
            other=b[t] if len(a)==len(b) and b[t+1]=='l' else '?'
            tag='multiple' if a[t]=='?' else 'agree' if same else 'dispute' if other in 'ao' and other!=a[t] else 'outside'
            target.append([k,j,w,order,len(cuts),m.start()+1,t+1,w[m.start()-1] if m.start() else '-',a[t],other,tag,
                         *[int(r[f]) for f in ('file','x','y','angle','width')]])
    Random(285117).shuffle(target)
    return [[i+1]+r for i,r in enumerate(target)]
def write_index():
    d=lookup()
    tbl('oval_index','number locus group EVA at count offset flat previous ZL IT sample file x y theta width',d)
    print(len(d),Counter((r[11],r[9]) for r in d))
def proof():
    photos={int(r['image'])-1006000:B/r['path'] for r in read('images.tsv')}
    fields=[]
    for n,*r in lookup():
        i,x,y,theta,w=r[-5:]
        image=photos[i].resolve().as_uri()
        scale=294/w
        item=f'<div class="tile"><img style="transform:scale({scale}) rotate({theta}deg) translate({-x}px,{-y}px)" src="{image}"><div class="rule"></div><b>{n}</b>'
        if r[4]>1:item+=f'<small>{r[3]} / {r[4]}</small>'
        fields.append(item+'</div>')
    return """<meta charset=utf-8><style>body{display:flex;flex-wrap:wrap;margin:0}
.tile{width:300px;height:132px;position:relative;overflow:hidden}
img{position:absolute;top:50%;left:50%;transform-origin:0 0}
.rule{position:absolute;inset:0;box-shadow:inset 0 0 0 1px #fff;background:
linear-gradient(90deg, #006b9166 1px, transparent 1px) top left / 30px 7px repeat-x,
linear-gradient(90deg, #006b9166 1px, transparent 1px) bottom left / 30px 7px repeat-x,
linear-gradient(180deg, #006b9166 1px, transparent 1px) top left / 7px 30px repeat-y,
linear-gradient(180deg, #006b9166 1px, transparent 1px) top right / 7px 30px repeat-y,
linear-gradient(90deg, #4087a535 1px, transparent 1px) top left / 30px 30px,
linear-gradient(180deg, #4087a535 1px, transparent 1px) top left / 30px 30px}
b,small{position:absolute;top:0;left:1px;color:#213b57;background:#fff;font:700 13px system-ui;padding:1px 3px}
small{left:auto;right:2px;color:#8c3600}</style>""" + ''.join(fields)
def display():
    from playwright.sync_api import sync_playwright
    import tempfile
    exe=sorted((Path.home()/'.cache/ms-playwright').glob('chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell'))[-1]
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/'proof.html';f.write_text(proof())
        browser=pw.chromium.launch(executable_path=str(exe))
        t=browser.new_page(viewport=dict(width=1200,height=1320))
        t.route('http://**/*',lambda r:r.abort());t.route('https://**/*',lambda r:r.abort())
        t.goto(f.as_uri());t.evaluate('Promise.all([...document.images].map(img=>img.decode()))')
        k=t.locator('.tile').count()
        for start in range(0,k,28):
            t.evaluate('window.scrollTo(0,'+str(132*(start//4))+')')
            t.evaluate('document.body.style.paddingBottom="1320px"')
            t.evaluate('window.scrollTo(0,'+str(132*(start//4))+')')
            t.screenshot(path='/tmp/oval408_'+str(1+start)+'.jpg',clip=dict(x=0,y=0,width=1200,height=min(7,(k-start+3)//4)*132),quality=97)
        browser.close()
if __name__=='__main__':
    if '--display' in sys.argv:display()
    else:write_index()
