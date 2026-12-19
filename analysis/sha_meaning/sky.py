"""A local contact print made from unmodified Yale scans and CSS viewports."""
from pathlib import Path
import math, json, zipfile, csv, random
from collections import defaultdict
from loci import BASE,SRC,table,folio,info
from html import escape
RDIR=SRC/'numbers/ordinal'


def view(cx,cy,angle,zoom,w,h,oid,offsetx=0,offsety=0):
    return ('<div class="plate" style="width:%spx;height:%spx"><img alt="" src="../stage38/numbers/ordinal/scans/%s.jpg" '
            'style="transform:translate(%spx,%spx) scale(%s) rotate(%srad) translate(%spx,%spx)"></div>'
            %(w,h,oid,w/2+offsetx,h/2+offsety,zoom,-angle,-cx,-cy))


def metadata():
    places=list(csv.DictReader((RDIR/'key.tsv').open(),delimiter='\t'))
    centers={};rows=[]
    for r in places:
        p=r['ring'].split('.')[0];f=folio(p)
        key=r['row']
        center=next(a[3] for a in f['lines'] if a[1]=='C')
        x=(center[0]+center[2])/2;y=(center[1]+center[3])/2
        oid=f['service'].split('/')[-1]
        box=next((a[3] for a in f['lines'] if a[0]==key),None)
        if box and r['id']:
            cx=(box[0]+box[2])/2;cy=(box[1]+box[3])/2
            theta=math.atan2(cx-x,y-cy)
            radius=math.hypot(cx-x,cy-y)
        else:
            cx=cy=theta=radius=0
        rows.append([r['ring'],int(r['n']),int(r['pos']),key,oid,cx,cy,theta,radius])
    return rows


def deck():
    rows=metadata()
    # Hide the leaf and the transcription while scoring. The photo itself is visible.
    random.Random(732116).shuffle(rows)
    out=[]; cards=[]
    for i,(ring,n,pos,k,oid,x,y,t,r) in enumerate(rows,1):
        chart=view(x,y,t,.585,345,300,oid,0,22) if r else '<div class="plate" style="width:345px;height:300px"></div>'
        cards.append('<section>'+chart+'<span>'+str(i)+'</span></section>')
        out.append([i,ring,n,pos,k,oid,x,y,round(t,7),round(r,1)])
    html="""<!doctype html><meta charset="utf-8"><title>MS 408 · Кольца</title>
<style>*{box-sizing:border-box}body{margin:0;background:#303438;color:white;font:18px system-ui}
main{width:1396px;display:grid;grid-template-columns:repeat(4,345px);gap:4px;}
.plate{position:relative;overflow:hidden;background:#777}img{position:absolute;transform-origin:0 0;left:0;top:0}
section{position:relative}span{position:absolute;top:0;left:0;background:#292d34;padding:0 5px}
footer{padding:10px;font-size:15px}</style>
<main>"""+''.join(cards)+"""</main><footer>Beinecke Rare Book and Manuscript Library, Yale University · MS 408. <a style="color:white" href="../stage30/refs/NOTICE.md">Voynich Explorer · источники координат</a></footer>"""
    (BASE/'stars_contact.html').write_text(html,encoding='utf-8')
    table('stars_cards.tsv','card ring n position address scan x y angle radius',out)


def project():
    cards=list(csv.DictReader((BASE/'stars_cards.tsv').open(),delimiter='\t'))
    votes=(BASE/'stars_picks.txt').read_text().split()
    positions=[]
    for r,code in zip(cards,votes,strict=True):
        i=int(r['card'])
        if code=='-':
            positions.append([i,r['scan'],0,0,'-',0])
            continue
        token=code.rstrip('?')
        dx,dy=map(int,token[:-1].split(','))
        dx=(dx-172.5)/.585;dy=(dy-172)/.585
        angle=float(r['angle'])
        x=float(r['x'])+dx*math.cos(angle)-dy*math.sin(angle)
        y=float(r['y'])+dx*math.sin(angle)+dy*math.cos(angle)
        positions.append([i,r['scan'],round(x),round(y),token[-1],int('?' not in code)])
    collisions=[]
    uncertain=set()
    for i,sc,x,y,k,_ in positions:
        if k=='-':continue
        for j,oid,u,v,c,q in positions[:i-1]:
            if sc==oid and c!='-' and math.hypot(x-u,y-v)<56:
                collisions.append([i,j,cards[i-1]['address'],cards[j-1]['address'],round(math.hypot(x-u,y-v),1)])
                uncertain.update((i,j))
    for r in positions:
        if r[0] in uncertain:r[-1]=0
    table('stars_collisions.tsv','id1 id2 label1 label2 pixels',collisions)
    table('stars_points.tsv','card scan x y figure assigned',positions)
    photos=[]
    for i,oid,x,y,k,ok in positions:
        chart=view(x,y,0,1.10,208,208,oid) if x else '<div class="plate" style="width:208px;height:208px"></div>'
        photos.append('<section>'+chart+'<span>'+str(i)+'</span></section>')
    html=(BASE/'stars_contact.html').read_text()
    html=html[:html.index('<main>')].replace('width:1396px','width:1268px').replace('repeat(4,345px)','repeat(6,208px)')+'<main>'+''.join(photos)+html[html.index('</main>'):]
    (BASE/'stars_close.html').write_text(html,encoding='utf-8')


if __name__=='__main__':
    deck()
    if (BASE/'stars_picks.txt').exists():project()
