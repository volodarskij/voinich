"""Exact maximum size of a distinct-word rectangle with five shared suffixes."""
from collections import defaultdict, Counter
from itertools import combinations
import random

def distinct(prefixes,suffixes,nmin=0):
    # Conflict graph: two starts whose generated word sets intersect.
    # A branch on any edge must lose at least one endpoint.
    prefixes=sorted(prefixes)
    if len(prefixes)<=nmin:return []
    wordset={}
    adj=[0 for _ in prefixes]
    for i,p in enumerate(prefixes):
        for s in suffixes:
            w=p+s
            mask=wordset.get(w,0)
            if mask:
                adj[i]|=mask
                others=mask
                while others:
                    bit=others&-others;others^=bit
                    adj[bit.bit_length()-1]|=1<<i
            wordset[w]=mask|(1<<i)
    if not any(adj):return prefixes
    best=0
    def search(active):
        nonlocal best
        if active.bit_count()<=max(nmin,best.bit_count()):return
        degree=max(((active&nb).bit_count(),i) for i,nb in enumerate(adj) if active>>i&1)
        if not degree[0]:
            best=active
            return
        i=degree[1]
        search(active&~(1<<i))
        search(active&~(adj[i]&active))
    search((1<<len(adj))-1)
    return [p for i,p in enumerate(prefixes) if best>>i&1]

def maxgrid(counts,threshold=1,allow_empty=False,reverse=False,unique=True):
    # Remove starts with fewer than five possible endings. Store each ending's
    # list of compatible starts as an integer bit set. Every shared prefix set
    # only shrinks as columns are added, so its size is an admissible bound.
    links=defaultdict(list)
    for w,n in counts.items():
        if n<threshold:continue
        if reverse:w=w[::-1]
        for j in range(1,len(w)+int(allow_empty)):
            links[w[:j]].append(w[j:])
    stems=sorted(p for p,v in links.items() if len(v)>=5)
    rev=defaultdict(int)
    for j,p in enumerate(stems):
        for s in links[p]:
            rev[s]|=1<<j
    items=sorted(rev.items(),key=lambda z:(-z[1].bit_count(),z[0]))
    best=(0,[],[])
    def walk(cols,mask,rest):
        nonlocal best
        for i,(s,ids) in enumerate(rest):
            if len(rest)-i < 5-len(cols):break
            if ids.bit_count()<=best[0]:break
            x=mask&ids
            if x.bit_count()<=best[0]:continue
            add=cols+[s]
            if len(add)==5:
                pp=[]
                while x:
                    bit=x&-x; x^=bit; pp.append(stems[bit.bit_length()-1])
                if unique:pp=distinct(pp,add,best[0])
                if len(pp)>best[0]:best=len(pp),pp,add
                continue
            opts=[]
            for j in range(i+1,len(rest)):
                y,js=rest[j]
                if js.bit_count()<=best[0]:break
                m=js&x
                if m.bit_count()>best[0]:opts.append((y,m))
            if len(opts)>=5-len(add):
                opts.sort(key=lambda t:-t[1].bit_count())
                walk(add,x,opts)
    walk([],(1<<len(stems))-1,items)
    v,p,s=best
    forms=[(a+b)[::-1] if reverse else a+b for a in p for b in s]
    if unique:assert len(set(forms))==v*5
    assert all(counts[w]>=threshold for w in forms)
    return best

def slow(counts,empty,reverse):
    pairs=defaultdict(set)
    for w in counts:
        if reverse:w=w[::-1]
        for j in range(1,len(w)+int(empty)):
            pairs[w[:j]].add(w[j:])
    pp=[p for p,v in pairs.items() if len(v)>=5]
    for n in range(len(pp),0,-1):
        for rows in combinations(pp,n):
            for ss in combinations(set.intersection(*(pairs[p] for p in rows)),5):
                if len({p+s for p in rows for s in ss})==n*5:return n
    return 0
def verify():
    rng=random.Random(243)
    for i in range(100):
        p=['a','ab','b','bb','c']
        ends=['a','b','c','ba','bb','bc','ca','cba']
        words=Counter(a+b for a in p for b in ends if rng.random()<.7)
        for e in [False,True]:
            for r in [False,True]:
                assert slow(words,e,r)==maxgrid(words,1,e,r)[0]
    starts=['h'+str(i)+'g' for i in range(14)]
    ends=['x'+str(i) for i in range(5)]
    words=Counter(a+b for a in starts for b in ends)
    assert maxgrid(words)[0]==14
    assert maxgrid(words,2)[0]==0
    assert maxgrid(Counter(w[::-1] for w in words),1,False,True)[0]==14
    print('400 brute force comparisons plus 3 planted tests passed')
if __name__=='__main__':verify()
