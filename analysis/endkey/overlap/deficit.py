"""Bounds on the missing words of an opaque two-grid assignment."""
from shared import *
from filters import nested
from functools import lru_cache

def near(cols,rev,full):
    # Union of starts missing up to one of the five endings.
    a,b,c,d,e=map(rev.get,cols)
    return ((a&b&c)&(d|e))|((d&e)&((a&b)|(b&c)|(a&c)))

def eligible(stems,bits,full):
    # For 5 disjoint pairs, <=9 total losses imply at least one pair with <=1.
    idx={stems[j]:j for j in bitindex(bits)}
    complete={stems[j] for j in bitindex(full)}
    return idx.keys(),sorted({u[i:] for u in idx for i in range(len(u)) if u[:i] in idx and (u in complete or u[:i] in complete)})

def costA(c,cols,t):
    return sum(t+s not in c for s in cols)
def cheap_pairs(c,cols,x,nearby,limit=4):
    # In a pair of cost <4 one of the two ends costs at most one.
    a=set()
    for t in nearby:
        a.add(t)
        if t.endswith(x):a.add(t[:-len(x)])
    out=[]
    for t in sorted(a):
        s=t+x
        # The near member is always known. Check its partner first.
        if t in nearby:v=costA(c,cols,s)
        else:v=costA(c,cols,t)
        if v>=limit:continue
        d=v+costA(c,cols,t if t in nearby else s)
        if d<limit:out.append((d,t,s))
    return sorted(out)

def alternatives(y,x,cols):
    if x+y not in cols:yield x+y,False
    if y.startswith(x) and y[len(x):] not in cols:yield y[len(x):],True

def first_pass(c,limit=9,empty=True):
    assert 0<=limit<=9
    stems,rev=index(c,empty,4)
    labels={s:rev[s] for s in sorted(rev) if rev[s].bit_count()>=14-limit}
    cache={}
    n=Counter()
    for cols,m in grids(rev,36-limit):
        n['A']+=1
        nearby,deltas=eligible(stems,near(cols,rev,m),m)
        if not deltas:continue
        n['pair-hit']+=1
        for x in deltas:
            opts=[]
            for y in cols:
                for d,side in alternatives(y,x,cols):
                    if d in labels and (rev[y]&rev[d]).bit_count()>=14-limit:
                        opts.append((y,d,side))
            if not opts:continue
            n['insertion']+=1
            cheap=cheap_pairs(c,cols,x,nearby)
            low=sum((list(t[0] for t in cheap)+[4]*5)[:5])
            if low>limit:continue
            n['5-pairs']+=1
            for y,d,side in opts:
                n['y-ed']+=1
                if y not in cache:cache[y]=list(nested(y,labels))
                col=rev[y]&rev[d]
                extra=[(s,t,orient) for s,t,orient in cache[y] if s!=d and s not in cols and (col&rev[s]).bit_count()>=14-limit]
                if len(extra)<2:continue
                n['extra']+=1
                yield n,stems,labels,cols,x,y,d,side,low,cheap,extra
    yield n,None
if __name__=='__main__':
    c=next(c for name,c in bank() if name=='LatinAll')
    dist=Counter()
    for item in first_pass(c,9):
        n=item[0]
        if len(item)==2:break
        _,stems,labels,cols,x,y,d,side,low,cheap,extra=item
        dist[low]+=1
        if sum(dist.values())%2500==0:print('step',n,dist,flush=True)
    print(n,dist)
