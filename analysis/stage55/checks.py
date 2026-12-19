from mechanism import *
rng=np.random.default_rng(551)
cycles=table('cycles.tsv','book unit period groups score null z p_max')
reset=table('reset.tsv','book boundary controls pairs within across drop lo hi')
order=table('order.tsv','book scope groups pairs similarity null p_upper')
def cos(a,b):
    return (a@b)/(np.linalg.norm(a)*np.linalg.norm(b))
def runs(rr):
    groups=[];prev=None
    for r in rr:
        if not r.good or len(r.words)<3:
            prev=None;continue
        if prev is None or not adjacent(prev,r) or prev.par!=r.par:groups.append([])
        groups[-1].append(r);prev=r
    return groups
def check_order(b,groups,tag):
    values=np.zeros(1000)
    count=n=0
    for g in groups:
        if len(g)<5:continue
        a=np.array(g)
        a=a/np.linalg.norm(a,axis=1,keepdims=True)
        sim=a@a.T
        idx=np.tile(np.arange(len(g)),(1000,1))
        idx[1:,1:-1]=1+rng.random((999,len(g)-2)).argsort(1)
        values+=sim[idx[:,:-1],idx[:,1:]].sum(1)
        n+=len(g)-1;count+=1
    order.writerow([b,tag,count,n,values[0]/n,values[1:].mean()/n,np.mean(values>=values[0]-1e-10)])
def cycle(b,groups,unit):
    # Fourier energy of the 76-dimensional profiles, summed within runs.
    periods=np.arange(2,9) if unit=='line' else np.arange(2,65)
    size=500
    sims=np.zeros((size,len(periods)))
    counts=np.zeros(len(periods),int)
    for g in groups:
        n=len(g)
        if n<5:continue
        x=norm(np.array([r.x for r in g]).astype(float))
        x-=x.mean(0)
        gram=x@x.T
        i,j=np.triu_indices(n,1)
        if unit=='line':
            keep=2*periods<=n
            idx=np.tile(np.arange(n),(size,1))
            idx[1:,1:-1]=1+rng.random((size-1,n-2)).argsort(1)
            sims[:,keep]+=gram[idx[:,i],idx[:,j]]@np.cos(2*np.pi*(j-i)[:,None]/periods[keep])
        else:
            lengths=np.array([r.x.sum() for r in g[:-1]])
            keep=2*periods<=lengths.sum()
            idx=np.tile(np.arange(n-1),(size,1))
            idx[1:]=rng.random((size-1,n-1)).argsort(1)
            starts=np.c_[np.zeros(size,int),np.cumsum(lengths[idx],axis=1)]
            sep=starts[:,j]-starts[:,i]
            # Accumulate weights by separation to avoid a 3D cosine array.
            width=int(lengths.sum())+1
            mat=np.bincount((sep+width*np.arange(size)[:,None]).ravel(),weights=np.broadcast_to(gram[i,j],sep.shape).ravel(),minlength=width*size).reshape(size,width)
            sims[:,keep]+=mat@np.cos(2*np.pi*np.arange(width)[:,None]/periods[keep])
        counts+=keep
    z=(sims-sims.mean(0))/np.maximum(sims.std(0),1e-12)
    peak=z.max(1)
    for k,p in enumerate(periods):
        if counts[k]:cycles.writerow([b,unit,p,counts[k],sims[0,k],sims[1:,k].mean(),z[0,k],np.mean(peak>=z[0,k]-1e-10)])
def compare(b,key,vals,ctrl):
    if not vals:return
    f,u,v=np.array(vals).T
    reset.writerow([b,key,ctrl,len(f),u.mean(),v.mean(),*stats(u-v,f)])
for b,rr in books.items():
    gs=runs(rr)
    check_order(b,[[r.x for r in g] for g in gs],'lines')
    pg=defaultdict(lambda:defaultdict(list))
    for r in rr:pg[r.p][r.par].extend(r.words)
    check_order(b,[[profile(w) for w in ps.values() if len(w)>=16] for ps in pg.values()],'paragraphs')
    for unit in ['line','glyph']:cycle(b,gs,unit)
    # Identically sized non-overlapping four-word windows.
    pgs=defaultdict(list)
    for r in rr:pgs[r.p].append(r)
    for mode in ['line','paragraph','same_spread','turn']:
        samples=[]
        if mode in ('line','paragraph'):
            pairs=[(u,v,u.words,v.words) for u,v in zip(rr,rr[1:]) if adjacent(u,v) and u.p==v.p and u.good and v.good and (u.par==v.par)==(mode=='line')]
        else:
            pairs=[]
            for g,h in zip(list(pgs.values()),list(pgs.values())[1:]):
                u,v=g[-1],h[0]
                if not u.spread or not v.spread or u.section!=v.section:continue
                if mode=='turn' and not (u.p==f'f{u.f}r' and v.p==f'f{u.f}v'):continue
                if mode=='same_spread' and not (u.p==f'f{u.f}v' and v.p==f'f{u.f+1}r'):continue
                pairs.append((u,v,pg[u.p][u.par],pg[v.p][v.par]))
        for u,v,a,c in pairs:
            if min(len(a),len(c))<8:continue
            w,x,y,z=map(profile,[a[-8:-4],a[-4:],c[:4],c[4:8]])
            samples.append((u.f,(cos(w,x)+cos(y,z))/2,cos(x,y)))
        compare(b,mode,samples,'4words')
direction=table('direction.tsv','book triples forward reverse gain_percent lo hi')
# Compare directions using the same fitted forward rule and the very same targets.
res=defaultdict(list)
rng=np.random.default_rng(552)
for j in range(3):
    pars=defaultdict(list)
    for r in books['ZL']:
        if r.fold!=j:pars[r.par].extend(r.words)
    _,H=nmf(np.array([profile(w) for w in pars.values() if len(w)>=16]),16)
    train=[p for p in getpairs(books['ZL'],'line') if p[0].fold!=j]
    w=infer(np.array([p[2] for p in train]),H)
    y=norm(np.array([p[3] for p in train]))-baseline(train,train)
    for b,rr in books.items():
        triples=[(g[i-1],g[i],g[i+1]) for g in runs(rr) if g[0].fold==j for i in range(1,len(g)-1)]
        test=[(u,v,u.x,v.x) for u,v,r in triples]
        truth=norm(np.array([v.x for u,v,r in triples]))-baseline(train,test)
        losses=[]
        for i in [0,2]:
            z=infer(np.array([t[i].x for t in triples]),H)
            losses.append(((truth-fitpred(w,z,y))**2).sum(1))
        res[b].append(np.c_[np.array([t[0].f for t in triples]),*losses])
for b,ls in res.items():
    f,a,c=np.vstack(ls).T
    direction.writerow([b,len(f),a.mean(),c.mean(),*stats(100*(c-a)/c.mean(),f)])
