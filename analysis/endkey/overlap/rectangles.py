"""Minimum missing types in the fixed 8-by-22 rectangle, allowing any strings."""
from cores import pairs,boxes
from shared import *
from math import comb
from random import Random
from itertools import product

def plain(tails,r,bound):
    """Second implementation, pure set intersections without bitsets or peeling."""
    starts=sorted([p for p,ss in tails.items() if len(ss)>=bound])
    def search(row,avail):
        need=r-len(row)
        if need==1:
            for a,x in avail:yield (*row,a),x
            return
        for i,(p,u) in enumerate(avail):
            if len(avail)-i<need:break
            pool=[]
            for q,v in avail[i+1:]:
                # With a tiny set first, intersection is considerably cheaper.
                m=u.intersection(v)
                if len(m)>=bound:pool.append((q,m))
            if len(pool)>=need-1:yield from search((*row,p),pool)
    yield from search((),[(p,tails[p]) for p in starts])
def topk(ts,ps,t):
    # For fixed starts any t highest column counts are optimal. Count tied subsets.
    histogram=Counter(s for p in ps for s in ts[p])
    rank=sorted(histogram,key=lambda s:(-histogram[s],s))
    best=tuple(rank[:t])
    if len(best)<t:
        return len(ps)*t-sum(histogram.values()),0,best
    low=histogram[best[-1]]
    mult=comb(sum(v==low for v in histogram.values()),sum(histogram[s]==low for s in best))
    return len(ps)*t-sum(histogram[s] for s in best),mult,best
def solve(ts,r,t,k,algo=boxes):
    assert 0<=k<t
    # If k cells are missing, at most k columns can be incomplete.
    checked={}
    for pp,s in algo(ts,r,t-k):
        pp=tuple(sorted(pp))
        assert pp not in checked and len(pp)==r and len(s)>=t-k
        score,mult,ss=topk(ts,pp,t)
        checked[pp]=(score,mult,ss,len(s))
    return checked
def small():
    rng=Random(70834)
    for it in range(120):
        r,t=rng.choice([(3,4),(2,3),(4,2)])
        k=rng.randrange(0,t)
        ts={str(i):{str(j) for j in range(7) if rng.random()<.57} for i in range(6)}
        brute={}
        for ps in combinations(ts,r):
            seq=[]
            for ss in combinations(map(str,range(7)),t):
                seq.append(sum(s not in ts[p] for p in ps for s in ss))
            if min(seq)<=k:brute[ps]=(min(seq),seq.count(min(seq)))
        x=solve(ts,r,t,k)
        assert x==solve(ts,r,t,k,plain)
        assert brute=={ps:v[:2] for ps,v in x.items() if v[0]<=k}
    print('120 exhaustive comparisons passed')
def main():
    small()
    names=['ch sh k lk ok qok ot qot','k lk ok qok ot qot','ch sh ok qok ot','qok ok qot ot','qok ok','ch sh']
    sizes=[(8,22,7),(6,27,7),(5,31,4),(4,33,1),(2,60,0),(2,100,0)]
    six='qokeedy qokedy oteedy qokar qotaiin qokey'.split()
    it=bank()
    c=next(it)[1]
    obs=pairs(c,False)
    matrix=[];hits=[]
    for j,(rn,dim) in enumerate(zip(names,sizes)):
        r,t,k=dim
        pp=rn.split()
        ends=sorted(set.intersection(*(obs[p] for p in pp)))
        assert (r,t)==(len(pp),len(ends))
        words={p+s for p in pp for s in ends}
        assert len(words)==r*t
        if not j:assert set(six)<=words
        print('open56',r,t,sum(c[w] for w in words),len(set(six)&words))
        for s in ends:
            for p in pp:
                matrix.append([r,t,p,s,p+s,c[p+s],int(p+s in six)])
    write('rectangles.tsv','rows columns start ending word occurrences original_six',matrix)
    stats=[]
    for g,c in it:
        if g not in ('LatinAll','Latin','LatinRef'): continue
        for empty in (False,True):
            raw=pairs(c,empty,15)
            for r,t,k in (sizes if g=='LatinAll' else sizes[:1]):
                x=solve(raw,r,t,k)
                if g=='LatinAll' and empty and r==8:
                    assert x==solve(raw,r,t,k,plain)
                    print('Second search by set intersection agrees on all',len(x),'sets')
                n=max([v[-1] for v in x.values()],default='<'+str(t-k))
                valid=[(v[0],ps,v[1],v[2]) for ps,v in x.items() if v[0]<=k]
                optimum=min((v[0] for v in valid),default='>'+str(k))
                best=sorted(q for q in valid if q[0]==optimum)
                distinct=sum(q[2] for q in best)
                item=[g,int(empty),r,t,k,len(x),n,optimum,len(best),distinct]
                print(*item,flush=True)
                stats.append(item)
                if not best:continue
                for rank,(missing,ps,mult,ss) in enumerate(best[:30]):
                    holes=[p+s for p in ps for s in ss if p+s not in c]
                    uniq=len({p+s for p in ps for s in ss})
                    assert len(holes)==missing
                    enc=lambda z:','.join(s or '∅' for s in z)
                    hits.append([g,int(empty),r,t,rank,enc(ps),enc(ss),missing,mult,uniq,enc(holes)])
    write('optima.tsv','dictionary empty rows columns search_limit candidates max_complete min_missing best_stem_sets best_tables',stats)
    write('witness.tsv','dictionary empty rows columns rank starts endings missing multiplicity distinct_cells absent',hits)
if __name__=='__main__':main()
