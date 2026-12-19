"""Generate pairs using only words 13 and later, also run order-reversal control."""
from collections import Counter, defaultdict
from bisect import bisect_right
from heapq import heappush, heappop
from corpus import corpus, write

def ms(key):
    return key.split(".")[0]
def number(key):
    return int(key.split(".")[1])
def change(key,n):
    return f"{ms(key)}.{number(key)+n:04d}"

def chain(points):
    # Longest increasing chain of nonoverlapping triples by both coordinates.
    ys,ends,queue,prev=[],[],[],{}
    for x,y in sorted(points):
        while queue and queue[0][0]<=x-3:
            u,v,k=heappop(queue)
            if k==len(ys):
                ys.append(v)
                ends.append((u,v))
            elif v<ys[k]:
                ys[k]=v
                ends[k]=(u,v)
        k=bisect_right(ys,y-3)
        prev[x,y] = ends[k-1] if k else None
        heappush(queue,(x,y,k))
    if not prev:return []
    q=max(queue,key=lambda p:p[2])
    tail=q[:2] if q[2]>=len(ends) else ends[-1]
    result=[]
    while tail:
        result.append(tail)
        tail=prev[tail]
    return result[::-1]

def triples(words):
    return zip(words,words[1:],words[2:])

def search(tails,reverse=False):
    df=Counter()
    for words in tails.values(): df.update(set(triples(words)))
    hits=defaultdict(list)
    index=defaultdict(list)
    for k in sorted(tails):
        w=tails[k]
        other=w[::-1] if reverse else w
        for j,t in enumerate(triples(other),13):
            if df[t]>30 or (reverse and df[t[::-1]]>30):continue
            for key,i in index.get(t,()):
                if ms(key)!=ms(k): hits[key,k].append((i,j))
        for i,t in enumerate(triples(w),13):
            if df[t]<=30 and (reverse or df[t]>=2):index[t].append((k,i))
    pairs={}
    for pair,p in hits.items():
        if len(p)<3:continue
        row=chain(p)
        if len(row)>=3:pairs[pair]=row
    print("Reverse" if reverse else "Forward",len(pairs),len(hits),Counter((ms(i),ms(j)) for i,j in pairs).most_common(20),flush=True)
    tag="reverse" if reverse else "pairs"
    write(tag+".tsv","a b anchors neighbors lengths_13_onwards coords triples_df",
          ([a,b,len(row),0 if reverse else sum((change(a,d),change(b,d)) in pairs for d in (-1,1)),
            f"{len(tails[a])},{len(tails[b])}"," ".join(f"{i},{j}" for i,j in row),
            " | ".join(" ".join(tails[a][i-13:i-10])+f" ({df[tails[a][i-13:i-10]]})" for i,_ in row)]
           for (a,b),row in sorted(pairs.items(),key=lambda kv:(-len(kv[1]),kv[0]))))
    return pairs

if __name__=="__main__":
    tails={k:tuple(w.norm for w in v[12:]) for k,v in corpus(True).items()}
    search(tails)
    search(tails,True)
