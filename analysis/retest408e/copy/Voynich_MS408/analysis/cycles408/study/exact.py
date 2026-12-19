"""Exact integer count of all reassignments of suffixes inside panels, with
optional conditioning on length. Includes comparisons ACROSS length groups.
A state is an unordered multiset of columns (suffix counts at each length).
"""
from corpus import *
import math
from math import comb,factorial,prod
from itertools import product,combinations,permutations
from functools import lru_cache

def convolve(a,b):
    v=Counter()
    for i,x in a.items():
        for j,y in b.items():v[i+j]+=x*y
    return v
def score(v):
    x,y=zip(*((a,b) for a,b,k in v))
    def clash(seq):return sum(comb(n,2) for n in Counter(seq).values())
    return clash(x),clash(y),clash(zip(x,y))

def count_exact(v):
    # Free exchange within each block k. Count equal (x,y) pairs across all k.
    # A and B changes of roles have identical distributions.
    blocks=sorted({k for x,y,k in v})
    total=Counter(k for x,y,k in v)
    def shapes(s):
        freq=Counter((k,u) for u,k in s)
        return tuple(sorted((tuple(freq[k,z] for k in blocks) for z in {q[1] for q in freq}),reverse=True))
    a=shapes([(x,k) for x,y,k in v])
    b=shapes([(y,k) for x,y,k in v])
    if sum(sum(s) for s in a if sum(s)>1)>sum(sum(s) for s in b if sum(s)>1):a,b=b,a
    # Rows used once anywhere do not affect a collision. They are counted at the base.
    rows=sorted((r for r in a if sum(r)>1),key=lambda r:(sum(u>0 for u in r),-sum(r)))
    def fill(t,arr):
        if not t:
            yield (0,)*len(arr),1;return
        avail=sum(arr);q=[0]*len(arr)
        def walk(i,left,mass,avail):
            if not left:
                yield tuple(q[:i]+[0]*(len(q)-i)),mass;return
            rest=avail-arr[i]
            for z in range(max(0,left-rest),min(left,arr[i])+1):
                q[i]=z
                yield from walk(i+1,left-z,mass*comb(arr[i],z),rest)
        yield from walk(0,t,1,avail)
    @lru_cache(None)
    def rec(i,cols):
        if i==len(rows):return {0:prod(factorial(sum(x)) for x in zip(*cols))}
        row=rows[i]
        # All k-slots on the row are distinguishable, as are all physical suffixes.
        weight=prod(factorial(t) for t in row)
        moves=Counter()
        for choice in product(*(fill(t,arr) for t,arr in zip(row,zip(*cols)))):
            draws=tuple(zip(*(s for s,_ in choice)))
            gained=sum(comb(sum(s),2) for s in draws)
            left=[tuple(x-y for x,y in zip(col,s)) for col,s in zip(cols,draws)]
            key=tuple(sorted((v for v in left if any(v)),reverse=True))
            moves[gained,key]+=weight*prod(w for _,w in choice)
        out=Counter()
        for (gain,state),mass in moves.items():
            for n,m in rec(i+1,state).items():out[gain+n]+=mass*m
        return dict(out)
    hist=rec(0,b)
    assert sum(hist.values())==prod(factorial(n) for n in total.values())
    rec.cache_clear()
    return hist
def brute(v):
    n=len(v);index=defaultdict(list)
    for i,(a,b,k) in enumerate(v):index[k].append(i)
    out=Counter()
    for pp in product(*(permutations(ix) for ix in index.values())):
        ans=list(v)
        for old,new in zip(index.values(),pp):
            for i,j in zip(old,new):ans[i]=(v[i][0],v[j][1],v[i][2])
        out[score(ans)[2]]+=1
    return out
def examples():
    from random import Random
    rng=Random(13981)
    for i in range(60):
        n=1+i%7
        v=[(rng.randrange(1+i%4),rng.randrange(1+i%5),rng.randrange(1+i%3)) for _ in range(n)]
        assert brute(v)==count_exact(v)
    # The same two glyphs may collide in different strata.
    assert count_exact([(1,1,1),(1,1,2),(2,2,1),(2,3,2)])=={0:2,1:2}
def distributions(src,trim,mode,parts):
    data=defaultdict(list)
    for r in parts:
        if r['set']==src and int(r['trim_o'])==trim:
            data[r['panel']].append((r['first'],r['last'],r['length'] if mode=='length' else 0))
    dist={0:1};p=s=b=n=0
    for v in data.values():
        u,w,x=score(v)
        n+=len(v);p+=u;s+=w;b+=x
        hist=count_exact(v)
        assert hist.get(x,0)>0
        dist=convolve(hist,dist)
    N=sum(dist.values())
    mean=sum(z*f for z,f in dist.items())/N
    g=sum(f for z,f in dist.items() if z>=b)
    l=sum(f for z,f in dist.items() if z<=b)
    return (n,p,s,b,p+s-2*b,mean,p+s-2*mean,g,l,N,g/N,l/N),dist

def run():
    examples()
    result=[];all_dist=[]
    parts=read('parts.tsv')
    for src in ('agree','one','paper','ZL','IT','plainZL','paperIT'):
        for trim,mode in product((1,0),('length','local')):
            info,dist=distributions(src,trim,mode,parts)
            result.append((src,trim,mode,*info))
            p,s=info[1:3]
            all_dist.extend((src,trim,mode,z,p+s-2*z,f) for z,f in sorted(dist.items()))
            print(src,trim,mode,info[0],info[4],round(info[6],4),*[round(q,6) for q in info[-2:]],flush=True)
    table('exact.tsv','set trim_o null n P S both one mu_both mu_one ge_both ge_one permutations p_both p_one',result)
    table('mass.tsv','set trim_o null both one multiplicity',all_dist)
if __name__=='__main__':run()
