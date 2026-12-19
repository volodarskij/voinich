"""Permutation test of a specified random-choice model for alternative encodings."""
from samples import *
from itertools import combinations
import numpy as np
REPS=19999
def parts(n):
    def go(t,ncolors):
        if len(t)==n: yield t
        else:
            for i in range(ncolors+1):yield from go(t+(i,),max(ncolors,i+1))
    yield from go((),0)

def subsets(edges,n):
    if n==8:
        legal=[t for t in parts(8) if all(t[i]!=t[j] for i,j in edges)]
        counts=Counter(max(p)+1 for p in legal)
        ex=min(legal,key=lambda t:(max(t),t))
        ex='|'.join('+'.join(P[k] for k,v in enumerate(ex) if v==u) for u in range(max(ex)+1))
        return min(counts),sum(v for k,v in counts.items() if k<=5),ex
    # Maximum clique (a lower bound on the number of labels).
    links={i:set() for i in range(n)}
    for i,j in edges:links[i].add(j);links[j].add(i)
    largest=()
    def go(t,rest):
        nonlocal largest
        if len(t)>len(largest):largest=t
        for i,k in enumerate(rest):
            if len(t)+len(rest)-i<=len(largest):break
            go(t+(k,),[v for v in rest[i+1:] if v in links[k]])
    go((),list(range(n)))
    return len(largest),'-','|'.join(S[i] for i in largest)
def g2(cols):
    # Axes are batch, alternative, context.
    x=cols.astype(float)
    expected=x.sum(axis=2)[:,:,None]*x.sum(axis=1)[:,None,:]/x.sum(axis=(1,2))[:,None,None]
    return (2*x*np.log(np.maximum(x,1e-12)/np.maximum(expected,1e-12))).sum(axis=(1,2))

def trial(rows,axis,strict,seed,reps=REPS):
    labels,other=(P,S) if axis=='P' else (S,P)
    n,m=len(labels),len(other)
    rng=np.random.default_rng(seed)
    data=[defaultdict(list) for _ in range(n)]
    for page,place,prev,i,j in rows:
        a,b=(i,j) if axis=='P' else (j,i)
        g=(page,place,prev if axis=='P' else '-') if strict else (page,)
        data[a][g].append(b)
    arr=np.array([np.bincount([v for vs in d.values() for v in vs],minlength=m) for d in data])
    out=[]
    for i,j in combinations(range(n),2):
        u,v=data[i],data[j]
        actual=arr[[i,j]]
        v0=g2(actual[None])[0]
        exchange=0;cells=0
        total=actual.sum(axis=0)
        sim=np.zeros((reps,m),dtype=np.int32)
        const=actual[0].copy()
        for key in sorted(u.keys() & v.keys()):
            cnt=Counter(u[key]+v[key])
            if len(cnt)<2:continue
            cells+=1
            exchange+=len(u[key])+len(v[key])
            cols=sorted(cnt)
            const-=np.bincount(u[key],minlength=m)
            # Sample exact allocations conditional on the two row totals
            # and every label count in the stratum.
            left=len(u[key])
            draw=rng.multivariate_hypergeometric([cnt[h] for h in cols],left,size=reps,method='marginals')
            sim[:,cols]+=draw.astype(np.int32)
        if exchange:
            sim+=const
            assert np.all(sim.sum(axis=1)==actual[0].sum()) and np.all(sim>=0) and np.all(sim<=total)
            # X log X is the only changing part of G^2 with both margins fixed.
            def phi(x):return x*np.log(np.maximum(1,x))
            val=phi(np.arange(int(total.max())+1))
            delta=2*((val[sim]+val[total-sim]).sum(axis=1)-val[actual].sum())
            ge=int((delta>=-1e-8).sum());gap=-delta.mean()
        else:ge=reps;gap=0
        out.append([i,j,labels[i],labels[j],int(actual.sum()),exchange,cells,round(v0,5),round(float(gap),5),ge,(1+ge)/(1+reps)])
    return out

def main():
    assert len(list(parts(8)))==4140
    details=[];stats=[]
    for k,(src,lines) in enumerate(sources()):
        rows=list(observations(lines))
        for axis in ['P','S']:
            for strict in (False,True):
                n=8 if axis=='P' else 22
                cells=trial(rows,axis,strict,91426+4*k+2*int(axis=='P')+int(strict))
                for u,v,*z in cells:details.append([src,axis,int(strict),*z])
                for count in (len(cells),259):
                    edges=[(r[0],r[1]) for r in cells if count*r[-1]<=.05]
                    item=[src,axis,int(strict),count,len(rows),len(edges),*subsets(edges,n)]
                    stats.append(item)
                    print(*item,flush=True)
    write('pairs.tsv','source axis conditional left right n exchangeable strata G2 excess ge p',details)
    write('classes.tsv','source axis conditional correction n exclusions min_classes_bound valid_partitions_le5 example_or_clique',stats)
if __name__=='__main__':main()
