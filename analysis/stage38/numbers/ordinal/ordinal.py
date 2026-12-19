"""Blind scores on shuffled images. No symbol transcriptions enter the tests."""
from collections import defaultdict, Counter
import numpy as np
from cards import D,write
from source import load
from hashlib import sha256
B=19999
def verify():
    for path in ('plan','scores'):
        digest,name=(D/(path+'.sha256')).read_text().split()
        assert sha256((D/name).read_bytes()).hexdigest()==digest

def data():
    key=load(D/'key.tsv')
    scores=(D/'scores.txt').read_text().split()
    assert sorted(int(r['id']) for r in key if r['id'])==list(range(1,len(scores)+1))
    groups=defaultdict(list)
    for r in key:
        s=scores[int(r['id'])-1] if r['id'] else '-'
        x={'a':'0','b':'2','c':'3','?':'-1','-':'-1'}.get(s,s)
        r.update(score=s,count=int(x),uncertain=int(s.isalpha()))
        groups[r['ring']].append(r)
    write(D/'labels.tsv',key)
    for ring,rows in groups.items():
        assert [int(r['pos']) for r in rows]==list(range(1,len(rows)+1))
        times=[int(r['clock'][:2])*60+int(r['clock'][3:]) for r in rows if r['clock']]
        print(ring, len(rows),'time descents',sum(a>b for a,b in zip(times,times[1:]+times[:1])))
    return groups

def patterns(n,base):
    j=np.arange(n)
    p=np.array([((j-i)*d%n)%base+1 for d in [1,-1] for i in range(n)])
    p[p==1]=0
    return np.unique(p,axis=0)

def trial(groups,mode):
    rng=np.random.default_rng(38021)
    fake=np.random.default_rng(923)
    hist=np.zeros(B,dtype=int)
    per=[]
    for ring,rows in groups.items():
        n=len(rows)
        x=np.array([r['count'] if mode!='strict' or not r['uncertain'] else -1 for r in rows])
        keep=x>=0
        direct=patterns(n,n)[:,keep]
        cycle=patterns(n,3)[:,keep]
        y=x[keep]
        if mode=='ideal':
            y=cycle[fake.integers(len(cycle))]
        a=(direct==y).sum(1).max()
        b=(cycle==y).sum(1).max()
        null=rng.permuted(np.broadcast_to(y,(B,len(y))),axis=1)
        best=np.zeros(B,dtype=int)
        for pattern in cycle:
            np.maximum(best,(null==pattern).sum(1),out=best)
        hist+=best
        per.append(dict(mode=mode,ring=ring,N=n,read=len(y),missing=n-len(y),ge2=int((y>=2).sum()),ge4=int((y>=4).sum()),need2=n-1,need4=n-3,direct=a,cycle=b))
    summary=dict(mode=mode,rings=len(per))
    for k in list(per[0])[2:]:
        summary[k]=sum(int(r[k]) for r in per)
    count=int((hist>=summary['cycle']).sum())
    summary.update(null_mean=round(hist.mean(),4),null_q025=int(np.quantile(hist,.025)),null_q975=int(np.quantile(hist,.975)),ge_obs=count,iterations=B,p=(count+1)/(B+1))
    print(summary)
    if mode=='ideal':assert summary['cycle']==summary['read'] and summary['p']<.05
    return per,summary,[dict(mode=mode,score=k,n=v) for k,v in sorted(Counter(hist).items())]
if __name__=='__main__':
    verify()
    groups=data()
    details=[];totals=[];counts=[]
    for mode in ('main','strict','ideal'):
        per,summary,hist=trial(groups,mode)
        details+=per;totals.append(summary);counts+=hist
    write(D/'by_ring.tsv',details)
    write(D/'summary.tsv',totals)
    write(D/'null.tsv',counts)
