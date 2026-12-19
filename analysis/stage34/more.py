from source import *
from random import Random
def selection():
 old=load(B.parent/'stage33/glyph/key.tsv')
 skip={r['p'] for r in old};rng=Random(235017)
 L=[]
 for p,q in {a.p:a.q for a in read()}.items():
    if p in skip:continue
    D=fol(p)
    if not D:continue
    pairs=defaultdict(list)
    seen=set()
    for k,g,box,t,*_ in D['glyphs']:
      if k in seen:continue
      seen.add(k)
      w=D['words'][k]
      if g in ('a','o') and w[3]==w[5]==g+'r' and t=='T1' and box:
        pairs[g].append((box,w[0]))
    if set(pairs)=={'a','o'}:
     for g in 'ao':
      (x,y,X,Y),s=rng.choice(pairs[g]);u=(x+X)//2;v=(y+Y)//2
      L.append(dict(card='P%03d'%len(L),p=p,q=q,locus=s,g=g,x=u,y=v,url=url(p,f'{u-24},{v-24},48,48')))
 write(B/'tip/test.tsv',L)
 fetch([('tip/other/'+e['card'],e['url']) for e in L],'tip/request.tsv')
if __name__=='__main__':selection()
