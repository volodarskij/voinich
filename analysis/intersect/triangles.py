"""Look for a necessary common subgraph under any word substitution."""
from grid import *
from itertools import product
from collections import Counter
TRI=['qokedy','qokeedy','qokeey']
def triangles(adj,k):
    nxt=defaultdict(set)
    for a,b in adj:
        if a<b and adj[a,b]>=k and adj[b,a]>=k and adj[a,a]>=k and adj[b,b]>=k:nxt[a].add(b)
    return [(a,b,c) for a in sorted(nxt) for b in sorted(nxt[a]) for c in sorted(nxt[a]&nxt.get(b,set()))]
def count_sources(groups):
    combined=Counter()
    for cat,seq in groups.items():
        adj=Counter((a,b) for _,s in seq for a,b in zip(s,s[1:]) if '#' not in [a,b])
        combined.update(adj)
        yield cat,adj
    yield 'pooled',combined
def info(cat,adj):
    out=[]
    for k in (1,2):
        tri=triangles(adj,k)
        out.append(dict(bank=cat,threshold=k,edges=sum(v>=k for v in adj.values()),
             doubles=sum(a==b and v>=k for (a,b),v in adj.items()),
             mutual_doubles=sum(a<b and v>=k and adj[b,a]>=k and min(adj[a,a],adj[b,b])>=k for (a,b),v in adj.items()),
             triangles=len(tri),examples=' | '.join(' '.join(t)for t in tri[:6])))
    return out
def examples():
    trace=defaultdict(dict)
    samples=[];raw=[]
    for mode in ('ZL','IT','ZL+'):
        loc=defaultdict(lambda:defaultdict(list)); counts=Counter()
        for q,b,p,l,i,w,u,v,r,s in tokens(mode):
            if v:
                loc[w,v][re.match(r'f[0-9]+|fRos',p)[0]].append((l,i,q,b))
                counts[w,v]+=1
        for a,b in product(TRI,repeat=2):
            trace[a,b][mode]=set(l for sites in loc[a,b].values() for l,*_ in sites)
        for group in ('all','M','T','outside_MT'):
            y={k: [(f,l,i,q,b) for f,sites in val.items() for l,i,q,b in sites if group=='all' or q==group or (q not in 'MT' and group=='outside_MT')] for k,val in loc.items()}
            for a,b in product(TRI,repeat=2):
                v=y.get((a,b),[])
                raw.append(dict(mode=mode,scope=group,a=a,b=b,n=len(v),leaves=len({z[0] for z in v}),
                                bifolios=len({z[-1] for z in v}),loci=' '.join(f'{z[1]}:{z[2]}' for z in v)))
        samples.extend(info(mode,counts)); samples.extend(info(mode+'_per_leaf',Counter({k:len(v) for k,v in loc.items()})))
    save('triad.tsv',raw)
    save('agreement.tsv',[dict(a=a,b=b,leaves=len({re.match(r'f[0-9]+|fRos',l)[0] for l in set.intersection(*d.values())}),
          loci=' '.join(sorted(set.intersection(*d.values())))) for (a,b),d in trace.items()])
    return samples
if __name__=='__main__':
    out=examples()
    for cat,adj in count_sources(books()):
        out.extend(info(cat,adj))
    save('triangles.tsv',out)
    print(*(r for r in out if r['threshold']==1),sep='\n')
