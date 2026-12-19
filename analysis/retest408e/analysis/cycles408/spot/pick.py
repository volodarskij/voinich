"""Pool the three searches and conceal source, parity and rank during inspection."""
from pathlib import Path
import math,sys,random
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent))
from core import read,write
def rows(s):return read('spot/'+s+'.tsv')
def table(s,*args):return write('spot/'+s+'.tsv',*args)
def field(r):return [float(r[k]) for k in ('cx','cy','yx','yy')]
def separate(a,b):return max(math.hypot(a[0]-b[0],a[1]-b[1]),math.hypot(a[2]-b[2],a[3]-b[3]))
def key(r):
    return -float(r['score']),int(r['page']),int(r['rank'])
def pick():
    records=rows('matches');pilot=rows('pilot_near')
    selection=[];summary=[]
    for q in rows('limits'):
        tag=q['mode'];mir=q['mirror']
        v=sorted([r for r in records if r['mode']==tag and r['mirror']==mir],key=key)
        floor=float(q['limit']);n=sum(float(r['score'])>=floor for r in v)
        assert n==int(q['ge'])
        take=min(max(20,n),60)
        summary.append([tag,mir,n,take,max(n-take,0)])
        selection.extend([r,i,0] for i,r in enumerate(v[:take],1))
    # Positive references and two instructive negative controls from the pilot.
    for q in rows('pilot_place'):
        if q['mirror']=='0' and q['mode']=='narrow':
            r,=[r for r in pilot if r['mode']=='narrow' and r['mirror']=='0' and r['page']==q['page'] and r['rank']==q['rank']]
            selection.append([r,0,1])
    for tag,i in [('narrow',2),('base',1)]:
        r,=[r for r in pilot if r['mode']==tag and r['mirror']=='0' and r['page']=='192' and int(r['rank'])==i]
        selection.append([r,0,-1])
    random.Random(57419).shuffle(selection)
    cards=[];ranks=[]
    for r,rank,p in selection:
        a,b,x,y=field(r);pg=int(r['page']);mir=int(r['mirror'])
        kind='D' if int(r['down']) else 'R'
        ix=next((k for k,g in enumerate(cards,1) if g[1]==pg and g[2]==mir and g[3]==kind and separate(g[8:],(a,b,x,y))<18),None)
        if ix is None:
            ix=len(cards)+1
            aim=90 if kind=='D' else 180 if mir else 0
            rotation=aim-float(r['angle'])
            span=max(148,math.hypot(x-a,y-b)+89)
            cards.append([ix,pg,mir,kind,(a+x)/2,(b+y)/2,round(rotation,5),round(span,5),a,b,x,y,p])
        ranks.append([ix,r['mode'],mir,rank,r['score'],pg,r['rank'],p])
    table('scope','mode mirror reached inspected omitted',summary)
    table('cards','id page mirror kind cx cy clockwise span x y u v pilot',cards)
    table('ranks','id mode mirror overall score page local pilot',ranks)
    print(len(cards),'cards')
if __name__=='__main__':pick()
