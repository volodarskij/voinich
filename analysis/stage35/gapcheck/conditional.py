"""Permutations preserving a specified coarse contingency table on each panel."""
import sys
sys.dont_write_bytecode=True
from collections import defaultdict
from itertools import permutations
import numpy as np
from check import N,corpus,trained,valid,grouped,matrix,rng,save

def partition(keys, distinguished):
    by=defaultdict(list)
    for i,k in enumerate(keys):
        by[k if k in distinguished else '_'].append(i)
    return list(by.values())

def permute(classes, n, random):
    out=np.broadcast_to(np.arange(n),(N,n)).copy()
    for c in classes:
        if len(c)>1:
            out[:,c]=random.permuted(out[:,c],axis=1)
    return out

def expectation(mat,left,right):
    # For each observed assignment its source and target vary independently
    # within their own classes. Each expected term is the cell mean.
    centered=mat.copy()
    for idx in left:
        centered[idx,:] = centered[idx,:].mean(0)
    for idx in right:
        centered[:,idx] = centered[:,idx].mean(1,keepdims=True)
    return centered.trace()

def sanity():
    mat=np.arange(25,dtype=float).reshape((5,5))**2
    a,b='syyss','aaoad'
    L,R=partition(a,'s'),partition(b,'a')
    # Enumerate admissible matchings in a miniature case.
    count=lambda v:sum(a[i]=='s' and b[j]=='a' for i,j in enumerate(v))
    allowed=[v for v in permutations(range(5)) if count(v)==count(range(5))]
    avg=np.mean([mat[np.arange(5),v].sum() for v in allowed])
    assert abs(avg-expectation(mat,L,R))<1e-10
    gen=rng('sanity')
    u,v=permute(L,5,gen),permute(R,5,gen)
    assert np.all(((np.array(list(a))[u]=='s') & (np.array(list(b))[v]=='a')).sum(1)==count(range(5)))
    assert abs(mat[u,v].sum(1).mean()-avg)<1.0

def run(book, mode, left, right, alphabet, groups, models):
    random=rng(book+mode+left+right+'condition')
    sums=defaultdict(lambda:np.zeros(2))
    sims=np.zeros(N)
    hits=0
    active=0
    for (q,p),rows in groups.items():
        n=len(rows)
        mat=matrix(rows,alphabet,models[q])
        L=partition([x[-1] for *_,x,y in rows],left)
        R=partition([y[0] for *_,x,y in rows],right)
        for _,_,name,i,x,y in rows:
            if x.endswith('s') and y.startswith('a'):
                hits+=1
                if left=='s':
                    locations.append(dict(book=book,mode=mode,site=name+'.w'+str(i),x=x,y=y))
        # Uniform over permutations with the specified cell counts.
        # A fixed admissible matching has the same number of preimages
        # (product over cells of factorials of counts) as every other one.
        a=permute(L,n,random)
        b=permute(R,n,random)
        base=expectation(mat,L,R)
        draw=mat[a,b].sum(1)-base
        if np.ptp(draw)>1e-8:
            active+=n
        sims+=draw
        sums[q]+=[n,mat.trace()-base]
    stats=np.array(list(sums.values()))
    total,gain=stats.sum(0)
    boot=stats[random.integers(len(stats),size=(N,len(stats)))].sum(1)
    low,high=np.quantile(boot[:,1]/boot[:,0],[.025,.975])
    p=(1+np.sum(sims>=gain-1e-9))/(N+1)
    assert abs(sims.mean()) < 6*sims.std()/np.sqrt(N)
    return dict(book=book,mode=mode,left=left,right=right,n=int(total),active=active,
                hits=hits,sum=gain,bits=gain/total,lo=low,hi=high,p=p)

if __name__=='__main__':
    sanity()
    summary,locations=[],[]
    for book in ('ZL','IT'):
        dots,gaps,alphabet=corpus(book,False)
        for mode,k in [('two',2),('baseline',1)]:
            groups=grouped(t for t in gaps if valid(t,k))
            train=[t for t in dots if valid(t,k)]
            models={q:trained(train,q,alphabet) for q in set(q for q,p in groups)}
            for left,right in [('s','a'),('sy','adq')]:
                summary.append(run(book,mode,left,right,alphabet,groups,models))
    save('conditional.tsv',summary)
    save('s_a.tsv',locations)
