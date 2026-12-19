"""Conditional tests of three consecutive groups. See PLAN.md."""
from pathlib import Path
import sys,itertools,functools,math
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import *
from paths import compact
import numpy as np
B=Path(__file__).parent
NAMES=['back','near','weave','weave_direction','two_edits']
@functools.lru_cache(maxsize=500000)
def single(a,b):
    if a==b or abs(len(a)-len(b))>1:return False
    if len(a)>len(b):a,b=b,a
    i=0
    while i<len(a) and a[i]==b[i]:i+=1
    return a[i+(len(a)==len(b)):] == b[i+1:]
def spliced(x,y,z):
    if min(len(x),len(y),len(z))<4 or x==y or x==z or y==z:return False
    for j in range(2,len(z)-1):
        a,b=z[:j],z[j:]
        if len(x)>=j+2 and len(y)>=len(b)+2 and x.startswith(a) and y.endswith(b):return True
        if len(y)>=j+2 and len(x)>=len(b)+2 and y.startswith(a) and x.endswith(b):return True
    return False
@functools.lru_cache(maxsize=300000)
def features(x,y,z):
    same=x==z and x!=y and len(x)>=3
    possible=len(x)>=3 and len(z)>=3 and x!=z and x!=y and y!=z
    near=possible and single(x,z)
    two=possible and single(x,y) and single(y,z)
    weave=spliced(x,y,z)
    direction=int(weave)-int(spliced(y,z,x))
    return (int(same),int(near),int(weave),direction,int(two))
def triples(version='ZL',units=1,phase=0,step=1):
    for p,lines in pages(version).items():
        for r,ws in lines:
            stride=2*step+1 if phase>=0 else 1
            for i in range(1+max(0,phase),len(ws)-1-step*2,stride):
                if not all(ws[i:i+2*step+1]) or not all(c=='.' for c in r.cuts[i:i+2*step]):continue
                first=ws[i];middle=ws[i+step];last=ws[i+step*2]
                f=compact if units else str
                yield (p,r.q,r.hand,r.lang,r.ill,r.name,i+1,len(ws),first,middle,last,f(first),f(middle),f(last))
def tables(rows,level):
    groups=defaultdict(list)
    for row in rows:
        p,q,h,l,a,addr,i,width,*words=row
        x,y,z=words[-3:]
        if level=='page':key=p,y
        elif level=='page.half':key=p,y,i<=width/2
        elif level=='page.edge':key=p,y,i==2,i+3==width
        elif level=='quir':key=q,h,l,a,y
        elif level=='window':key=p,y,(int(addr.split('.')[1])-1)//6
        else:raise ValueError(level)
        groups[key].append((x,z))
    for k,g in groups.items():
        n=len(g);y=k[-1] if level=='quir' else k[1]
        yield k,np.asarray([[features(x,y,z) for _,z in g] for x,_ in g],dtype=np.int8)
def assess(rows,level,nmc=0,seed=6312):
    rng=np.random.default_rng(seed)
    sums=np.zeros((5,5));stats=Counter()
    dims=np.zeros(5);data=[];varrows=0
    for k,t in tables(rows,level):
        n=t.shape[0]
        real=t.trace(axis1=0,axis2=1,dtype=np.int64)
        sums[0]+=real
        if n<2:sums[1]+=real;continue
        means=t.mean((0,1))
        centered=t-t.mean(0)-t.mean(1)[:,None]+means
        v=(centered**2).sum((0,1))/(n-1)
        sums[1]+=n*means
        sums[2]+=v
        movable=v>1e-10
        dims+=n*movable
        if not movable.any():continue
        sums[3]+=real;sums[4]+=n*means
        if nmc:data.append(t)
    observed,expected,var,focus,base=sums
    if nmc:
        sim=np.zeros((nmc,5),np.int32)
        for t in data:
            n=len(t);j=np.arange(n)
            if n==2:
                p=rng.integers(0,2,size=nmc)
                sim+=t[0,p]+t[1,1-p];continue
            for a in range(0,nmc,512):
                c=min(nmc,a+512)-a
                idx=rng.permuted(np.broadcast_to(j,(c,n)),axis=1)
                sim[a:a+c]+=t[j,idx].sum(1,dtype=np.int32)
        assert np.all(abs(sim.mean(0)-base)<1+6*np.sqrt(var/nmc)),(sim.mean(0),base)
        p=((sim>=focus).sum(0)+1)/(nmc+1)
    else:p=['']*5
    return [(nm,len(rows),int(dims[i]),int(observed[i]),round(expected[i],5),round(np.sqrt(var[i]),6),round((observed[i]-expected[i])/np.sqrt(var[i]),4) if var[i]>1e-10 else '',p[i]) for i,nm in enumerate(NAMES)]
def inject(rows):
    # Plant a return by exchanging only third words among matched central contexts.
    fake=list(rows)
    groups=defaultdict(list)
    for j,r in enumerate(rows):groups[r[0],r[-2]].append(j)
    for group in groups.values():
        available=group.copy()
        for i in group:
            x,y,z=rows[i][-3:]
            choose=next((k for k in available if rows[k][-1]==x and x!=y and len(x)>=3),available[0])
            r=rows[choose];available.remove(choose)
            fake[i]=rows[i][:10]+(r[10],)+rows[i][-3:-1]+(r[-1],)
    assert Counter((r[0],r[-2],r[-1]) for r in rows)==Counter((r[0],r[-2],r[-1]) for r in fake)
    return fake
def run():
    report=[];record=[]
    for v,units,phase,step in [('ZL',1,p,1) for p in (0,1,2,-1)]+[('IT',1,-1,1),('ZL',0,-1,1),('ZL',1,-1,2),('IT',1,-1,2)]:
        rows=list(triples(v,units,phase,step))
        main=(v,units,phase,step)==('ZL',1,0,1)
        settings=[('page',19999 if main else (4999 if phase in (1,2) else 0))]
        if main:settings+=[('page.half',4999),('page.edge',4999),('quir',4999),('planted',1999)]
        if phase==-1 and v=='ZL' and units==1:settings+= [('page.half',0),('page.edge',0),('window',0),('quir',0)]
        for lev,mc in settings:
            test=assess(inject(rows) if lev=='planted' else rows,'page' if lev=='planted' else lev,mc)
            report.extend([(v,units,phase,step,lev,mc,*r) for r in test])
            if lev=='page' or lev=='planted':print(v,units,phase,step,lev,test,flush=True)
        if phase==-1 and units==1 and step==1:
            for r in rows:record.append((v,*r,*features(*r[-3:])))
    tsv(B/'report.tsv','edition units phase step permutation mc metric n movable count expectation sd z p',report)
    tsv(B/'rows.tsv','edition page quire hand language section line column width w1 w2 w3 x y z '+' '.join(NAMES),record)
if __name__=='__main__':run()
