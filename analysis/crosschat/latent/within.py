from run import *
for ed in ['ZL','IT']:
    pages,q,X=get(ed)
    meta={r.p:(r.q,r.hand,r.lang,r.ill) for r in iv.read(ed) if r.kind=='P0'}
    g=np.array([''.join(meta[p])+p[-1] for p in pages])
    print(ed,np.unique(g,return_counts=True))
    for k in set(g):
        ix=g==k; X[ix]-=X[ix].mean(0)
    rev=np.arange(len(X))^1
    t=np.zeros_like(X); pred=np.zeros((4,*X.shape))
    for k in sorted(set(q)):
        test=q==k; tr=X[~test];s=tr.std(0)
        t[test]=X[test]/s
        pred[:,test]=predict(X[rev[test]]/s,fit(tr/s))
    # permutation of entire paired leaves within strata, preserving r/v
    rng=np.random.default_rng(814)
    perm=np.zeros((9999,55),int)
    for k in set(g[::2]):
        ix=np.where(g[::2]==k)[0]
        perm[:,ix]=rng.permuted(np.broadcast_to(ix,(9999,len(ix))),axis=1)
    def assoc(a):
        u,v=a[::2],a[1::2]
        return (u*v).sum(0)/np.sqrt((u*u).sum(0)*(v*v).sum(0))
    print('r/v',np.round(assoc(t),3))
    for method,v in zip(methods,pred):
        err=(v-t)**2
        score=1-err.sum()/(t*t).sum()
        print(method,round(score,4),np.round(1-err.sum(0)/(t*t).sum(0),3))
        print('remaining',np.round(assoc(t-v),3))
    a,b=t[::2],t[1::2]
    null=(a*b[perm]).sum(1)/np.sqrt((a*a).sum(0)*(b*b).sum(0))
    print('max-8 p',(1+(np.abs(null).max(1)[:,None]>=abs(assoc(t))).sum(0))/10000)
    for k in sorted(set(q)):
        print('without',k,'k dy qo',np.round(assoc(t[q!=k])[[3,7,0]],2))
    print('dy extremes',[(pages[i],round(X[i,7]*100,1),round(X[i+1,7]*100,1)) for i in np.argsort(X[::2,7]+X[1::2,7])[[0,-1]]*2])
    ws=defaultdict(list)
    for r in iv.read(ed):
        if r.kind=='P0':ws[r.p].extend(w for w in r.words if w.endswith('y'))
    for mode in ('types','exclusive','no_single_dy'):
        vals=[]
        for i,p in enumerate(pages):
            w=ws[p]
            if mode=='types':w=set(w)
            if mode=='exclusive':w=set(w)-set(ws[pages[rev[i]]])
            if mode=='no_single_dy':w=[s for s in w if s!='dy']
            vals.append((sum(s.endswith('dy') for s in w)+.5)/(len(w)+1))
        z=np.array(vals)[:,None]
        for k in set(g):z[g==k]-=z[g==k].mean()
        print(mode,assoc(z))
