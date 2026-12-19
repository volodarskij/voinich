from pathlib import Path
import sys,csv,math
from collections import defaultdict,Counter
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'stage35'))
from iv import read
abc='oeaydiklrtnqshcpfmg'
N=1<<len(abc)
def encode(w):
    v=0
    for c in w:v^=1<<abc.index(c)
    return v
def fwht(v):
    a=v.copy()
    h=1
    while h<N:
        z=a.reshape(-1,h*2)
        x=z[:,:h].copy()
        z[:,:h]+=z[:,h:]
        z[:,h:]=x-z[:,h:]
        h*=2
    return a
def save(name,cols,rows):
    with (D/(name+'.tsv')).open('w') as f:
        out=csv.writer(f,delimiter='\t')
        out.writerow(cols.split());out.writerows(rows)
def make(book):
    groups=defaultdict(list)
    for r in read(book):
        if r.kind not in ('P0','P1') or r.lang not in ('A','B'):continue
        w=r.words
        if all(w) and len(w)>=4:
            i=len(w)//2
            groups['line',r.q,r.p,len(w),r.start].append((r.name,encode(''.join(w[:i])),encode(''.join(w[i:]))))
        start=0
        for i,b in enumerate(w):
            if not b or (i and r.cuts[i-1]!='.'):start=i if b else i+1
            if i<=start or not b:continue
            y=int(b.startswith(('qo','da')))
            if b[y:] and b[y] in 'oa':
                x=w[i-1]
                for kind in ('word','prefix'):
                    if kind=='prefix' and i-start<2:continue
                    key=(kind,r.q,r.p,b[y],x[-2:],len(x),i==1)
                    val=encode(x if kind=='word' else ''.join(w[start:i]))
                    groups[key].append((r.name+'#'+str(i+1),val,y))
    rng=np.random.default_rng(62)
    pairs=defaultdict(list)
    for (kind,q,p,*_),g in groups.items():
        rng.shuffle(g)
        for (u,a,b),(v,c,d) in zip(g[::2],g[1::2]):
            if kind=='line':
                pos=[a^b,c^d];neg=[a^d,c^b]
            else:
                if b==d:continue
                pos=[a if b else c];neg=[c if b else a]
            pairs[kind].append((q,p,u,v,pos,neg))
    return pairs

def hist(pairs):
    return sum(sign*np.bincount([v for r in pairs for v in r[j]],minlength=N) for sign,j in [(1,4),(-1,5)])
# Four disjoint groups of quires. No mask is selected on its own test fold.
def fold(q):return (ord(q)-65)%4
assert np.array_equal(fwht(fwht(np.arange(N,dtype=np.int64))),np.arange(N)*N)
results=[];detail=[];summary=[]
for book in ('ZL','IT'):
    for kind,pairs in make(book).items():
        def units(g):return sum(len(r[4]) for r in g)
        H=hist(pairs)
        for f in range(4):
            test=[r for r in pairs if fold(r[0])==f]
            train=H-hist(test)
            w=fwht(train)
            k=int(np.abs(w[1:]).argmax()+1)
            direction=1 if w[k]>0 else -1
            def hit(v):return (v&k).bit_count()%2==int(direction<0)
            a=b=0
            for q,p,u,v,pos,neg in test:
                real=sum(map(hit,pos));ctrl=sum(map(hit,neg))
                a+=real;b+=ctrl
                detail.append([book,kind,f,q,p,u,v,real,ctrl,len(pos)])
            n=units(test)
            assert 2*(a-b)==direction*sum(int(t)*(-1)**((j&k).bit_count()) for j,t in enumerate(hist(test)) if t)
            results.append([book,kind,f,''.join(sorted(set(r[0] for r in test))),''.join(c for i,c in enumerate(abc) if k>>i&1),int(direction<0),units(pairs)-n,round(abs(w[k])/2/(units(pairs)-n),5),n,a,b,round((a-b)/n,5)])
        d=defaultdict(lambda:np.zeros(2))
        for bk,task,f,q,p,u,v,a,b,n in detail:
            if bk==book and task==kind:d[q]+=[a-b,n]
        ar=np.array(list(d.values()))
        boot=ar[np.random.default_rng(63).integers(len(ar),size=(10000,len(ar)))].sum(1)
        subset=[r for r in results if r[:2]==[book,kind]]
        n=sum(r[8] for r in subset)
        summary.append([book,kind,n,sum(r[9] for r in subset),sum(r[10] for r in subset),*np.round([ar[:,0].sum()/n,*np.quantile(boot[:,0]/boot[:,1],[.025,.975])],5)])
save('folds','book task fold testQuires mask parity trainN trainDelta testN real control testDelta',results)
save('pairs','book task fold quire page first second real control n',detail)
save('scores','book task n real control delta low high',summary)
