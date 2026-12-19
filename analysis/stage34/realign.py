"""Audit the second-reading field. All decisions about scoring frozen beforehand."""
from source import *
from random import Random
from shutil import copyfile
D=B/'tip'
def entry(p,loc):return next(w for w in fol(p)['words'] if w[0]==loc)
def getset():
 assert fol('f17r')['fields']['words'][3:6]==['ZL3b','IT2a','RF1b']
 old=load(D/'test.tsv')
 data=[dict(**r,ZL=w[3],IT=w[4] or '-',RF=w[5] or '-') for r in old for w in [entry(r['p'],r['locus'])]]
 write(D/'fields.tsv',data)
 for r in load(B/'end/key.tsv'):
  z=next(d for d in load(B/'end/initial.tsv') if d['id']==r['id'])
  assert all(r[k]==z[k] for k in r if k!='b')
 catalog={r['url']:r['card'] for r in old}
 skip={r['p'] for r in load(B.parent/'stage33/glyph/key.tsv')};rng=Random(235017)
 new=[]
 Z={r.name:r for r in read()}
 for p,q in {r.p:r.q for r in Z.values()}.items():
    if p in skip:continue
    V=fol(p)
    if not V:continue
    pairs=defaultdict(list);seen=set()
    for k,g,box,t,*_ in V['glyphs']:
      if k in seen:continue
      seen.add(k);w=V['words'][k]
      name,j=w[0].rsplit('.w',1)
      if g in ('a','o') and w[3]==w[4]==g+'r' and t=='T1' and box:
        if name not in Z or Z[name].words[int(j)-1:int(j)]!=[w[3]]:continue
        pairs[g].append((box,w[0]))
    if set(pairs)=={'a','o'}:
     for g in 'ao':
      (x,y,X,Y),s=rng.choice(pairs[g]);u=(x+X)//2;v=(y+Y)//2
      link=url(p,f'{u-24},{v-24},48,48')
      card='C%03d'%len(new)
      new.append(dict(card=card,p=p,q=q,locus=s,g=g,x=u,y=v,url=link,previous=catalog.get(link,'-')))
      if link in catalog:copyfile(D/'other'/(catalog[link]+'.jpg'),D/'IT/other'/(card+'.jpg'))
 write(D/'IT/list.tsv',new)
 fetch([('tip/IT/other/'+e['card'],e['url']) for e in new],'tip/IT/request.tsv')
if __name__=='__main__':getset()
