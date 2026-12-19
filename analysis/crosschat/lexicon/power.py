from bridge import *
for ed in ['ZL','IT']:
    data,base=collect(ed)
    freq=Counter((len(data['A',a['A']]),len(data['B',a['B']])) for a in load(D/(ed+'_bridge.tsv')))
    @lru_cache(None)
    def bg(p,d):
        c=base[p,d];h=Counter();s=sum(c.values())
        for u,v in c.items():
            h['L'+u[:2]]+=v/s;h['R'+u[-2:]]+=v/s
        return h
    def profile(l,w):
        out=Counter();n=Counter(a[0] for a in data[l,w])
        for d,p,u,r in data[l,w]:
            v=bg(p,d)
            for x,t in v.items():out[d,x]-=t/n[d]
            out[d,'L'+u[:2]]+=1/n[d];out[d,'R'+u[-2:]]+=1/n[d]
        return out
    words=[w for l,w in data if l=='A' and ('B',w) in data]
    sizes=np.log([[len(data[l,w]) for l in 'AB'] for w in words])
    pool=[np.argsort(((sizes-np.log(v))**2).sum(1))[:40] for v in freq.elements()]
    from scipy.sparse import csr_matrix
    X=[];Y=[];V=[];index={}
    for j,l in enumerate(('A','B')):
        for i,w in enumerate(words):
            for t,v in profile(l,w).items():
                X.append(j*len(words)+i);Y.append(index.setdefault(t,len(index)));V.append(v)
    M=csr_matrix((V,(X,Y)),shape=(2*len(words),len(index)))
    K=(M[:len(words)]@M[len(words):].T).toarray()
    rng=np.random.default_rng(535);passed=0
    cut=sum(a['A'].startswith('old') for a in load(D/(ed+'_bridge.tsv')))
    for _ in range(500):
        selected=[]
        for g in pool:
            i=rng.choice(g)
            while i in selected:i=rng.choice(g)
            selected.append(i)
        ix=np.array(selected);rng.shuffle(ix)
        perm=np.hstack([rng.permuted(np.broadcast_to(g,(499,len(g))),axis=1) for g in (ix[:cut],ix[cut:])])
        passed+=int((1+sum(K[ix,perm].sum(1)>=K[ix,ix].sum()-1e-10))/500<.025)
    print(ed,passed,500)
