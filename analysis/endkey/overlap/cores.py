"""Enumerate rectangles with a chosen count of rows and lower bound on columns."""
from shared import *

def pairs(words,empty,low=1):
    tails=defaultdict(set)
    for w in words:
        for i in range(1-int(empty),len(w)+int(empty)):
            tails[w[:i]].add(w[i:])
    return {p:ss for p,ss in tails.items() if len(ss)>=low}

def boxes(tails,rows,minimum):
    # Repeatedly eliminating rows/columns of insufficient degree is safe.
    while True:
        counts=Counter(s for ss in tails.values() for s in ss)
        tmp={p:{s for s in ss if counts[s]>=rows} for p,ss in tails.items() if len(ss)>=minimum}
        tmp={p:ss for p,ss in tmp.items() if len(ss)>=minimum}
        if len(tmp)==len(tails):
            tails=tmp
            break
        tails=tmp
    bank=sorted({s for ss in tails.values() for s in ss})
    ids={s:1<<v for v,s in enumerate(bank)}
    start=sorted(tails,key=lambda p:(-len(tails[p]),p))
    data=[(s,sum(ids[t] for t in tails[s])) for s in start]
    def walk(prefixes,opts):
        need=rows-len(prefixes)
        if need==1:
            for p,m in opts:
                yield (*prefixes,p),[bank[i] for i in bitindex(m)]
            return
        for i,(p,m) in enumerate(opts):
            if len(opts)-i<need:break
            pool=[(q,z) for q,v in opts[i+1:] if (z:=m&v).bit_count()>=minimum]
            if len(pool)>=need-1:
                yield from walk((*prefixes,p),pool)
    yield from walk((),data)

if __name__=='__main__':
    for name,c in bank():
        if name not in ['open56','LatinAll']:continue
        for reverse in [False,True]:
            raw=pairs([w[::-1] if reverse else w for w in c],True,10)
            for r,t in [(8,22),(5,31),(6,27),(4,33),(2,100)]:
                if reverse and name=='LatinAll':continue
                total=Counter()
                ex={}
                for p,s in boxes(raw,r,t):
                    total[len(s)]+=1
                    ex.setdefault(len(s),p)
                print(name,reverse,r,t,total.total(),max(total,default=0),ex.get(max(total,default=0),()),flush=True)
