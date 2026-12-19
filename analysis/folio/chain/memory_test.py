"""Predict first EVA character with successively longer histories."""
from collections import Counter, defaultdict
from math import log2
from chain import FILES, D
from source import read, write

def test(book):
    counts=defaultdict(Counter)
    samples=[]
    for r in read(book):
        if r.kind!='P0': continue
        for i in range(3,len(r.words)):
            w=r.words[i-3:i+1]
            if not all(w) or r.cuts[i-3:i]!=['.']*3: continue
            history=''.join(t[-1] for t in reversed(w[:-1]))
            keys=[(r.lang,history[:n]) for n in range(4)]
            target=w[-1][0]
            samples.append((r.q,keys,target))
            for k in keys:
                for q in (None,r.q):
                    counts[q,k][target]+=1
                    counts[q,k]['total']+=1
    alphabet=set(t for _,_,t in samples)
    scores=defaultdict(Counter)
    for q,keys,t in samples:
        p=1/len(alphabet)
        for n,k in enumerate(keys):
            a,b=counts[None,k],counts[q,k]
            p=(a[t]-b[t]+50*p)/(a['total']-b['total']+50)
            for group in (q,'ALL'):
                scores[group][n]-=log2(p)
                if n==0: scores[group]['N']+=1
    write(D/f'{book}-memory.tsv',[dict(quire=q,N=c['N'],**{f'bits{i}':round(c[i]/c['N'],6) for i in range(4)}) for q,c in scores.items()])

if __name__=='__main__':
    for b in FILES: test(b)
