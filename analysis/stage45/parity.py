from pathlib import Path
import numpy as np
from collections import defaultdict
import re,csv,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'stage35'))
from iv import read
rng=np.random.default_rng(45)
def sequences(book,unit):
    runs=[]; prev=None
    for r in read(book):
        if r.kind not in ('P0','P1') or not all(r.words) or len(' '.join(r.words))<4:
            prev=None
            continue
        if prev!=r.p or r.start:runs.append([])
        runs[-1].append(r)
        prev=None if r.end else r.p
    for g in runs:
        f=int(re.search(r'\d+',g[0].p)[0])
        if unit=='lines':
            if len(g)>=4:yield f,g[0].name,''.join(r.words[0][0] for r in g)
        else:
            for r in g:
                if len(r.words)>=3:yield f,r.name,''.join(w[0] for w in r.words)
def table(name,cols):
    t=csv.writer((D/name).open('w'),delimiter='\t',lineterminator='\n')
    t.writerow(cols.split())
    return t
import random
from collections import Counter
pr=random.Random(45)
abc='oeaydiklrtnqshcpfmg'
lags=table('lags.tsv','unit book k pairs observed shuffle euler movable')
contrast=table('contrast.tsv','unit book k N observed euler p_two')
scores=table('scores.tsv','unit book model N accuracy loss gain low high')
def trail(s,edges):
    while True:
        d={k:pr.sample(v,len(v)) if len(v)>1 else v[:] for k,v in edges.items()}
        a=[s[0]]
        while d.get(a[-1]):a.append(d[a[-1]].pop())
        if len(a)==len(s):return ''.join(a)
def analyze(unit,book,groups):
    B=499
    hits=np.zeros((B+1,10))
    dif=np.zeros((B+1,4))
    n=np.zeros(10)
    expected=n.copy()
    movable=n.copy()
    for f,loc,s in groups:
        edges=defaultdict(list)
        for a,b in zip(s,s[1:]):edges[a].append(b)
        samples=[s]
        if any(len(set(v))>1 for v in edges.values()):
            samples.extend(trail(s,edges) for _ in range(B))
        for t in samples[1:3]:
            assert t[0]==s[0] and Counter(zip(t,t[1:]))==Counter(zip(s,s[1:]))
        m=np.frombuffer(''.join(samples).encode(),dtype='u1').reshape(len(samples),-1)
        p=sum(c*(c-1) for c in Counter(s).values())/(len(s)*(len(s)-1))
        for k in range(1,min(11,len(s))):
            h=(m[:,k:]==m[:,:-k]).sum(1)
            hits[:,k-1]+=h
            n[k-1]+=len(s)-k
            expected[k-1]+=p*(len(s)-k)
            if np.ptp(h):movable[k-1]+=len(s)-k
            if k%2==0 and k<=8 and len(s)>k+1:
                target=m[:,k+1:]
                dif[:,k//2-1]+=(target==m[:,1:-k]).sum(1)-.5*((target==m[:,2:1-k]).sum(1)+(target==m[:,:-k-1]).sum(1))
    print(unit,book)
    for k in range(10):
        row=[unit,book,k+1,int(n[k]),hits[0,k]/n[k],expected[k]/n[k],hits[1:,k].mean()/n[k],int(movable[k])]
        lags.writerow(row)
        print(k+1,int(n[k]),*np.round(row[4:7],3),int(movable[k]))
    for k,y in zip([2,4,6,8],dif.T):
        y=y/n[k]
        p=min(1,2*min(np.mean(y>=y[0]),np.mean(y<=y[0])))
        contrast.writerow([unit,book,k,int(n[k]),y[0],y[1:].mean(),p])
        print('contrast',k,*np.round([y[0],y[1:].mean(),p],4))
def cases(groups):
    for f,loc,s in groups:
        for i in range(2,len(s)):
            a,b,c=s[i-2:i+1]
            yield f,abc.index(c),[(),(b,),(a,), (i%2,b),(i%2,a)]
for unit in ['lines','words']:
    count=[defaultdict(lambda:np.zeros(len(abc))) for _ in range(5)]
    for f,c,keys in cases(sequences('ZL',unit)):
        if f%3:
            for d,k in zip(count,keys):d[k][c]+=1
    for book in ['ZL','IT']:
        groups=[g for g in sequences(book,unit) if g[0]%3==0]
        analyze(unit,book,groups)
        by=defaultdict(list)
        for f,c,keys in cases(groups):
            ps=[]
            for d,k,parent in zip(count,keys,[-1,0,0,1,2]):
                p=d[k]+(.5 if parent<0 else 32*ps[parent])
                ps.append(p/p.sum())
            ps.append(.75*ps[1]+.25*ps[2])
            p=np.array(ps)
            by[f].append(np.r_[-np.log2(p[:,c]),p.argmax(1)==c,1])
        sums=np.array([np.sum(v,0) for v in by.values()])
        avg=sums.sum(0)/sums[:,-1].sum()
        bs=sums[rng.integers(len(sums),size=(5000,len(sums)))].sum(1)
        bs/=bs[:,[-1]]
        for j,name in enumerate('freq lag1 lag2 parity1 parity2 blend'.split()):
            ci=np.percentile(bs[:,1]-bs[:,j],[2.5,97.5])
            row=[unit,book,name,int(sums[:,-1].sum()),avg[6+j],avg[j],avg[1]-avg[j],*ci]
            scores.writerow(row)
            print(name,*np.round(row[4:],4))
