"""Independent finite enumeration for small cases and illustrated obstructions."""
from names7 import *
import random
def brute(eqs,lo):
    # Enumerate all nonnegative integer width assignments then read key off each
    # word at those offsets. Deliberately does not use allowed() or solve().
    keys=sorted(set(''.join(x for x,y in eqs)))
    maximum=[min(len(y)//x.count(c) for x,y in eqs if c in x) for c in keys]
    for widths in product(*(range(lo,z+1) for z in maximum)):
        lengths=dict(zip(keys,widths))
        if not all(sum(lengths[c] for c in x)==len(y) for x,y in eqs):continue
        values=defaultdict(set)
        for x,y in eqs:
            i=0
            for c in x:
                values[c].add(y[i:i+lengths[c]])
                i+=lengths[c]
        if all(len(s)==1 for s in values.values()):
            d={c:next(iter(s)) for c,s in values.items()}
            assert all(expand(x,d)==y for x,y in eqs)
            return d
    return None
@lru_cache(None)
def candidates(x,y):
    # Each possibility is a set of cut positions n_0 <= ... <= n_k.
    from itertools import combinations_with_replacement
    opts=set()
    for cuts in combinations_with_replacement(range(len(y)+1),len(x)-1):
        c=(0,)+cuts+(len(y),)
        key={a:y[c[i]:c[i+1]] for i,a in enumerate(x)}
        if all(y[c[i]:c[i+1]]==key[a] for i,a in enumerate(x)):
            opts.add(tuple(sorted(key.items())))
    return sorted(opts)
def join(eqs):
    # Independent enumeration of all cuts in EACH output, then natural joins.
    fr=sorted([candidates(x,y) for x,y in eqs],key=len)
    def concat(k,key):
        if k==len(fr):return key
        for row in fr[k]:
            if all(key.get(a,b)==b for a,b in row):
                f=concat(k+1,{**key,**dict(row)})
                if f is not None:return f
    return concat(0,{})
def main():
    gen=random.Random(69222)
    def word(symbols,n):return ''.join(gen.choice(symbols) for k in range(n))
    out=[]
    for lo in (0,1):
        for sample in ('unrelated','feasible','perturbed'):
            counts=Counter()
            for i in range(2500):
                key={c:word('uv',gen.randint(lo,3)) for c in 'abc'}
                lhs=[word('abc',gen.randint(0,5)) for r in range(gen.randint(1,4))]
                rhs=([word('uv',gen.randint(0,7)) for _ in lhs] if sample=='unrelated' else
                     [expand(z,key) for z in lhs])
                if sample=='perturbed':
                    k=gen.randrange(len(rhs))
                    rhs[k]=rhs[k][1:] if rhs[k] else 'v'
                eq=list(zip(lhs,rhs))
                pred=solve(eq,lo)
                gold=brute(eq,lo)
                back=solve(eq[::-1],lo)
                assert (pred is None)==(gold is None)==(back is None),(eq,lo,pred,gold)
                if sample=='feasible':assert pred is not None
                counts[int(pred is not None)]+=1
            out.append([lo,sample,sum(counts.values()),counts[1],counts[0],0])
    table('name_validation','minimum family tested yes no discrepancies',out)
    # Two more compact obstructions. For the historical order they already
    # rule out the first three labels in both directions, without joining ch.
    out=[]
    for ed,end,mode,unit,v in inscriptions():
        for variant in list(forms):
            chart=tableau(variant,0)
            for dec in (0,1):
                qt=cmp(v[:3],[chart[p] for p in 'TJV'],1,dec)
                k=join(qt)
                assert (solve(qt) is None)==(k is None)
                out.append([ed,end,mode,unit,variant,dec,int(k is not None),describe(k)])
    table('name_three','edition end mode joined variant decode ok key',out)
    print(len(out),sum(r[-2] for r in out))
    assert not any(r[-2] for r in out if r[-4]=='label')
if __name__=='__main__':main()

