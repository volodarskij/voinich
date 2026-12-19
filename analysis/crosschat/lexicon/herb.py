from names import *
from itertools import combinations
def run(ed):
    words=defaultdict(list);meta={}
    for r in read(ed):
        if r.kind=='P0' and r.ill=='H':
            words[r.p].extend(w for w in r.words if w)
            meta[r.p]=(r.q,r.hand,r.lang)
    pages=sorted(words);ids={p:i for i,p in enumerate(pages)}
    pairs=defaultdict(list)
    for name,p in sets.items():
        if name in ['Neill','Holm','Some','Indian']:continue
        for a,b in combinations(sorted(p&set(pages)),2):
            if meta[a][0]!=meta[b][0]:pairs[a,b].append(name)
    N=len(pages)
    gs=defaultdict(list)
    for p in pages:gs[meta[p]].append(ids[p])
    rng=np.random.default_rng(411)
    perm=np.zeros((19999,N),int)
    for g in gs.values():perm[:,g]=rng.permuted(np.broadcast_to(g,(19999,len(g))),axis=1)
    left,right=np.array([(ids[a],ids[b])for a,b in pairs]).T
    out=[]
    for mode in ['whole','initial','first5','variants','rare']:
        def vocab(p):
            x=words[p]
            if mode=='initial':return set(x[:1])
            if mode=='first5':return set(x[:5])
            if mode=='variants':return {w for u in x for w in edit(u)}
            return set(x)
        vocabularies=[vocab(p)for p in pages]
        counts=Counter(w for v in vocabularies for w in v)
        v=np.zeros((N,len(counts)))
        for j,w in enumerate(sorted(counts)):
            v[:,j]=[int(w in z) for z in vocabularies]
            if mode=='rare':v[:,j]*=np.log((N+1)/(counts[w]+1))
        v/=np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-10)
        K=v@v.T
        s=K[left,right].mean()
        sim=K[perm[:,left],perm[:,right]].mean(1)
        print(ed,mode,len(pairs),round(s,5),round(sim.mean(),5),(1+sum(sim>=s-1e-10))/20000)
        if mode=='whole':
            for (a,b),tags in pairs.items():
                intersection=sorted(set(words[a])&set(words[b]),key=lambda w:(counts[w],w))
                out.append(dict(a=a,b=b,tags=','.join(tags),first_a=words[a][0],first_b=words[b][0],common=' '.join(intersection),exclusive=' '.join(w for w in intersection if counts[w]==2)))
    write(D/(ed+'_herbs.tsv'),out)
for ed in ['ZL','IT']:run(ed)
