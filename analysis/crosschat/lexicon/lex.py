from pathlib import Path
import sys,re,os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
from scipy.optimize import milp,LinearConstraint,Bounds
from collections import Counter,defaultdict
from functools import lru_cache
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'stage38'))
from source import read,write,load,fol
@lru_cache(None)
def edit(w):
    v={w:'copy'}
    for a,b in [('k','t'),('ch','sh'),('l','r'),('e','')]:
        for x,y in [(a,b),(b,a)]:
            for i in range(len(w)+1):
                if w.startswith(x,i) and (x or w[max(0,i-1):i+1].find('e')>=0):
                    v[w[:i]+y+w[i+len(x):]]=a+'~'+b
    if re.search('ai*n$',w):
        v[w[:-1]+'in']='i'
        if w.endswith('in'):v[w[:-2]+'n']='i'
    if w.startswith('qo'):v[w[1:]]='q'
    if w.startswith('o'):v['q'+w]='q'
    return v
def cover(c):
    w=sorted(c);ids={v:i for i,v in enumerate(w)}
    A=np.zeros((len(w),len(w)))
    for i,u in enumerate(w):
        for v in edit(u):
            if v in ids:A[ids[v],i]=1
    cost=np.array([1-.2*c[v]/sum(c.values()) for v in w])
    s=milp(cost,integrality=1,bounds=Bounds(0,1),constraints=LinearConstraint(A,1,np.inf),options={'mip_rel_gap':0})
    assert s.success and min(A@np.rint(s.x))>=1
    return [v for i,v in enumerate(w) if s.x[i]>.5]
def run(ed):
    c=defaultdict(Counter);meta={}
    for r in read(ed):
        if r.kind=='P0':
            c[r.p].update(w for w in r.words if w)
            meta[r.p]=(r.q,r.hand,r.lang,r.ill)
    records=[];bases={}
    for p in c:
        if not c[p]:continue
        b=cover(c[p]);bases[p]=b
        records.append(dict(page=p,tokens=sum(c[p].values()),types=len(c[p]),seeds=len(b),forms=' '.join(b)))
    write(D/(ed+'_seeds.tsv'),records)
    print(ed,len(records),[sum(r[k] for r in records) for k in ['tokens','types','seeds']],flush=True)
    leaves=[r['leaf'] for r in load(D.parent/'state_ZL.tsv') if r['side']=='r']
    groups=defaultdict(list)
    for i,l in enumerate(leaves):groups[meta[l+'r']].append(i)
    rng=np.random.default_rng(38);N=len(leaves)
    perm=np.zeros((19999,N),int)
    for g in groups.values():perm[:,g]=rng.permuted(np.broadcast_to(g,(19999,len(g))),axis=1)
    output=[]
    freq=Counter(); sub=defaultdict(Counter)
    for a,v in c.items():freq.update(v);sub[meta[a][0]].update(v)
    for mode in ('copy','min','all','new','top20','conditional'):
        M=np.zeros((N,N));hits=[];totals=[];counts=[];details=[]
        for i,l in enumerate(leaves):
            p=l+'r';B=c[p] if mode!='min' else bases[p]
            gen=Counter()
            for u in B:
                for v in edit(u):
                    if v not in c[p]:gen[v]+=c[p][u]
            if mode=='top20':gen=sorted(gen,key=lambda v:(-gen[v],sub[meta[p][0]][v]-freq[v],v))[:20]
            possible=set(gen) if mode!='copy' else set()
            if mode not in ('new','top20','conditional'):possible.update(c[p])
            counts.append(len(possible))
            for j in groups[meta[p]]:
                t=c[leaves[j]+'v'];h=sum(t[w] for w in possible)
                den=sum(t.values()) if mode!='conditional' else sum(n for w,n in t.items() if w not in c[p]);M[i,j]=h/den
                if i==j:
                    hits.append(h);totals.append(den)
                    details.append(dict(page=p,target=l+'v',mode=mode,n=len(possible),hits=h,total=den,new=' '.join(sorted(possible.intersection(t)-c[p].keys()))))
        avg=M.trace()/N;null=M[np.arange(N),perm].mean(1)
        print(ed,mode,'hits',sum(hits),sum(totals),'options',sum(counts),'mean',round(avg,4),'null',round(null.mean(),4),'p',(1+sum(null>=avg-1e-10))/20000,flush=True)
        output+=details
    write(D/(ed+'_test.tsv'),output)
if __name__=='__main__':
    for e in ('ZL','IT'):run(e)
