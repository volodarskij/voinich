"""Exact fixed-margin tests of end-of-line contacts and m runs."""
from pilot import *
from itertools import groupby
from math import comb
ALPHA=.05/6
def crosses(a,b):
    return a.p==b.p and a.line+1==b.line and not a.end and not b.start

def summarize_exact(name,obs,null,n):
    x=np.arange(len(null))
    def tilt(beta):
        w=null*np.exp((x-x.max())*beta if beta>=0 else x*beta)
        return w/w.sum()
    crit=next((k for k in range(len(null)) if null[k:].sum()<=ALPHA),len(null))
    lo,hi=-5.,5.
    for _ in range(60):
        b=(lo+hi)/2
        if tilt(b)[:obs+1].sum()>.05:lo=b
        else:hi=b
    return dict(test=name,N=n,observed=obs,expected=float(null@x),sd=np.sqrt(null@(x-null@x)**2),
                p=null[obs:].sum(),critical=crit,power15=tilt(math.log(1.5))[crit:].sum(),
                power2=tilt(math.log(2.))[crit:].sum(),upper95=math.exp(hi) if hi<4.999 else 'inf')

def horizontal(rows,onlyd=True):
    groups=defaultdict(list)
    for r in rows:
        f,s=parse(r.words[-1])
        if s not in (0,2) or (onlyd and f!='d') or len(r.words)<2 or r.cuts[-1]!='.' or not r.words[-2]:continue
        groups[r.p,f].append((s==0,r.words[-2].endswith('n')))
    observed=0; null=np.ones(1);N=0;raw=np.zeros((2,2),dtype=int)
    for entries in groups.values():
        n=len(entries); N+=n
        a,b=map(sum,zip(*entries));observed+=sum(x and y for x,y in entries)
        for x,y in entries:raw[int(x),int(y)]+=1
        weight=np.array([comb(a,k)*comb(n-a,b-k)/comb(n,b) if b>=k else 0 for k in range(min(a,b)+1)])
        null=np.convolve(null,weight)
    print('horizontal',onlyd,'aiin/am by non-n/n',raw.tolist())
    return summarize_exact('6.end-n-dam' if onlyd else 'end-n-am',observed,null,N)

def vertical(rows,onlyd=False):
    """Count assignments of m indicators over a page given exact margins.
    State at each row = group counts assigned, previous m indicator, adjacent hits.
    Condition first/non-first and above/below median for the broad m test.
    For the d-only diagnostic keep other outcomes fixed, shuffle d end labels within page.
    """
    obs=0; N=0; null=np.ones(1)
    for p,rgroup in groupby(rows,lambda r:r.p):
        block=list(rgroup);med=np.median([len(r.words) for r in block])
        ok=[bool(r.words[-1]) and not r.end for r in block]
        y=[int(r.words[-1].endswith('m')) for r in block]
        g=[(-1 if not ok[i] else int(r.start)*2+int(len(r.words)>med)) for i,r in enumerate(block)]
        if onlyd:g=[0 if ok[i] and parse(r.words[-1])[0]=='d' else -1 for i,r in enumerate(block)]
        K=1 if onlyd else 4
        totals=tuple(sum(yy for yy,gg in zip(y,g) if gg==k) for k in range(K))
        remaining=Counter(g)
        paths={(tuple([0]*K),0,0):1}
        for i,r in enumerate(block):
            edge=bool(i>0 and ok[i-1] and g[i]>=0 and crosses(block[i-1],r));N+=edge
            if edge:obs+=y[i-1]*y[i]
            k=g[i]; remaining[k]-=1
            q=defaultdict(int)
            for (prevcounts,last,score),ways in paths.items():
                for yy in ((0,1) if k>=0 else (y[i],)):
                    tally=prevcounts
                    if k>=0:
                        v=prevcounts[k]+yy
                        if not v<=totals[k]<=v+remaining[k]:continue
                        tally=prevcounts[:k]+(v,)+prevcounts[k+1:]
                    q[tally,yy,score+int(edge)*yy*last]+=ways
            paths=q
        vec=np.zeros(max(t[-1] for t in paths)+1)
        for (tally,last,score),ways in paths.items():
            assert tally==totals
            vec[score]+=ways
        assert np.isclose(vec.sum(),float(math.prod(comb(g.count(i),v) for i,v in enumerate(totals))))
        null=np.convolve(null,vec/vec.sum())
    return summarize_exact('v-m-dam' if onlyd else '3.v-m',obs,null,N)

def all_exact(rows):
    return [vertical(rows),horizontal(rows),vertical(rows,True),horizontal(rows,False)]
if __name__=='__main__':
    for t in all_exact(data()):print(t)
