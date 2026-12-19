import sys,re,itertools
from collections import defaultdict,Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'stage38'))
from source import read,load,write
from math import prod
allsets=[]
for ed in ['ZL','IT']:
    loc=defaultdict(list); meta={}
    for r in read(ed):
        if r.kind!='P0':continue
        meta[r.p]=(r.q,r.hand,r.lang,r.ill)
        for i,w in enumerate(r.words):
            if w:loc[w].append((r.p,r.name,i+1))
    allsets.append(loc)
    for w in sorted(loc):
        if re.search('cheai*n$',w):print(ed,w,len(loc[w]),' '.join(x[1] for x in loc[w])[:200])
group=defaultdict(list)
for r in load(Path('../state_ZL.tsv')):
    if r['side']=='r':group[meta[r['leaf']+'r']].append(r['leaf'])
maps=[]
for loc in allsets:maps.append({w:{s[0] for s in a} for w,a in loc.items()})
common={w:maps[0][w]&maps[1][w] for w in maps[0].keys() & maps[1].keys()}
edges=[]
for w in sorted(common):
    if re.search('ai*n$',w) and w[:-1]+'in' in common:edges.append((w,w[:-1]+'in'))
print('edges',len(edges))
write(Path('graph.tsv'),[dict(short=a,long=b,nshort=len(common[a]),nlong=len(common[b]),both=' '.join(sorted(common[a]&common[b]))) for a,b in edges])
for unique in (False,True):
    prob=1.; found=0
    for g in group.values():
        hits=defaultdict(list)
        for a,b in edges:
            if unique and any(len(m[w])!=2 for m in maps for w in [a,b]):continue
            for i,j in itertools.product(g,repeat=2):
                if {i+'r',j+'v'}<=common[a]&common[b]:
                    hits[i,j].append((a,b))
        if hits:
            print(unique,len(g),len(hits),[(i,z)for (i,j),z in hits.items() if i==j])
            found+=sum(i==j for i,j in hits)
            import numpy as np
            rng=np.random.default_rng(411+len(g))
            x=rng.permuted(np.broadcast_to(np.arange(len(g)),(50000,len(g))),axis=1)
            prob*=np.mean(~np.any(np.array([x[:,g.index(i)]==g.index(j) for i,j in hits]),0))
    print('at least one',1-prob,found)
for stem in ['che','']:
    for loc in allsets:
        d=defaultdict(set)
        for w in loc:
            if re.fullmatch('.*'+stem+'ai*n',w):
                for p,l,i in loc[w]:d[p].add(len(re.search('a(i*)n$',w)[1]))
        print(stem,[i for g in group.values()for i in g if {0,1,2}<=d[i+'r']&d[i+'v']])
for loc in allsets:
    matches=defaultdict(list)
    for w in loc:
        m=re.fullmatch('(.*)a(i*)n',w)
        if not m:continue
        for p,l,i in loc[w]:
            for n in range(2,len(m[1])+1):
                matches[p,m[1][-n:]].append((int(l.split('.')[1]),i,len(m[2]),w))
    for g in group.values():
        for p in g:
            for suf in sorted({s for pg,s in matches if pg==p+'r'}):
                a,b=[[z[2] for z in sorted(matches[pg,suf])] for pg in [p+'r',p+'v']]
                if len(set(a)&set(b))>=3:print('family',p,suf,a,b)
