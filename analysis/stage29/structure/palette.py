"""Exploratory. Learn a seam potential outside each quire, then predict ordering
conditional on the unordered words and the two ends of each run."""
import study as st
from collections import Counter,defaultdict
import numpy as np
def expected(w):
    # m = number of exchangeable interior slots.
    m=len(w)-2
    for i,x in enumerate(w[:-1]):
        for j,y in enumerate(w[1:],1):
            if i!=j and (i>0 or j<len(w)-1):
                yield (x[-1],y[0]),1/m
def rates(v):
    return np.stack([v[...,0]/v[...,1],v[...,2]/v[...,3],v[...,4]/v[...,5],v[...,6]/v[...,7]],axis=-1)
def view(v):
    rv=rates(v)
    return dict(observed=rv[0].tolist(),random=rv[1].tolist(),weighted=rv[2].tolist(),
                simulations95=np.quantile(rv[3:],[.025,.975],axis=0).tolist())
def run(path,seed,mc=1024,draws=499):
    rng=np.random.default_rng(seed)
    rows=st.load(path)[0]
    lines=defaultdict(list)
    counts=defaultdict(Counter)
    baselines=defaultdict(Counter)
    for (q,_),runs in rows.items():
        for run in runs:
            w=list(map(st.symbols,run))
            lines[q].append(w)
            counts[q].update((x[-1],y[0]) for x,y in zip(w,w[1:]))
            for key,val in expected(w):baselines[q][key]+=val
    total=sum(counts.values(),Counter())
    reference=sum(baselines.values(),Counter())
    estimates={}
    ess=[]
    # Separate random stream for the optional training-only temperature fit.
    rng_t=np.random.default_rng(seed+100)
    candidates=256
    by_n=defaultdict(list)
    letters=sorted({z for k in reference for z in k})
    idx={z:i for i,z in enumerate(letters)}
    for q,b in lines.items():
        for w in b:by_n[len(w)].append((q,w))
    training=[]
    L=len(letters)
    for n,blk in by_n.items():
        m=len(blk)
        x=np.array([[L*idx[a[-1]] if j<n-1 else 0 for j,a in enumerate(w)] for q,w in blk])
        y=np.array([[idx[a[0]] if j else 0 for j,a in enumerate(w)] for q,w in blk])
        jj=np.broadcast_to(np.arange(n),(m,candidates+1,n)).copy()
        jj[:,1:,1:-1]=1+rng_t.random((m,candidates,n-2)).argsort(-1)
        ii=np.arange(m)[:,None,None]
        edges=x[ii,jj[:,:,:-1]]+y[ii,jj[:,:,1:]]
        training.append((np.array([q for q,w in blk]),edges.astype('int16')))
    temperatures={}
    calibrated={}
    for q,blocks in lines.items():
        # Expected counts relative to the random arrangement, 5 pseudocounts.
        wgt={k:np.log2((total[k]-counts[q][k]+5)/(reference[k]-baselines[q][k]+5))
             for k in set(reference)|set(total)}
        lookup=np.zeros(L*L)
        for (x,y),value in wgt.items():lookup[L*idx[x]+idx[y]]=value
        logits=np.concatenate([lookup[edges[qs!=q]].sum(-1) for qs,edges in training])
        target=logits[:,0].sum()
        lo,hi=0.,3.
        for _ in range(13):
            t=(lo+hi)/2
            z=np.exp2(t*logits[:,1:])
            estimated=((z*logits[:,1:]).sum(1)/z.sum(1)).sum()
            if estimated>target:hi=t
            else:lo=t
        temperatures[q]=t
        ag=np.zeros((draws+3,8))
        cal=np.zeros_like(ag)
        for w in blocks:
            u=sorted(set(w)); ids={x:i for i,x in enumerate(u)}
            ll=np.array(list(map(len,u)))
            d=st.table(u)
            score=np.array([[wgt.get((x[-1],y[0]),0.) for y in u] for x in u])
            n=len(w)
            order=np.broadcast_to([ids[t] for t in w],(1+mc,n)).copy()
            order[1:,1:-1]=order[1,1:-1][np.argsort(rng.random((mc,n-2)),axis=-1)]
            a,b=order[:,:-1],order[:,1:]
            keep=(ll[a]>=3)&(ll[b]>=3)
            close=d[a,b]
            distinct=(a!=b)&keep
            x,y=order[:,:-2],order[:,2:]
            far=(ll[x]>=3)&(ll[y]>=3)&(close[:,:-1]==2)&(close[:,1:]==2)&(x!=y)
            v=np.stack([score[a,b].sum(1),np.full(1+mc,n-1),
                        ((close&1)*distinct).sum(1),distinct.sum(1),
                        ((d[x,y]&1)*far).sum(1),far.sum(1),
                        (keep&(close==0)).sum(1),keep.sum(1)],axis=1)
            probs=np.exp2(v[1:,0])
            probs/=probs.sum()
            ess.append(1/np.sum(probs**2))
            ag[0]+=v[0]
            ag[1]+=v[1:].mean(0)
            ag[2]+=np.sum(probs[:,None]*v[1:],axis=0)
            ag[3:]+=v[1:][np.searchsorted(np.cumsum(probs),rng.random(draws))]
            cp=np.exp2(v[1:,0]*t)
            cp/=cp.sum()
            cal[2]+=np.sum(cp[:,None]*v[1:],axis=0)
            cal[3:]+=v[1:][np.searchsorted(np.cumsum(cp),rng_t.random(draws))]
        cal[:2]=ag[:2]
        calibrated[q]=cal
        estimates[q]=ag
    return dict(columns=['mean seam score, log2','adjacent edit','lag2 edit','adjacent exact'],
                mc=mc,draws=draws,seed=seed,ess=np.quantile(ess,[0,.01,.5,1]).tolist(),
                overall=view(sum(estimates.values())),small=view(sum(a for q,a in estimates.items() if q not in ('M','T'))),
                by_quire={q:view(a) for q,a in estimates.items()},
                calibrated=dict(temperature=temperatures,overall=view(sum(calibrated.values())),
                                small=view(sum(a for q,a in calibrated.items() if q not in ('M','T'))),
                                by_quire={q:view(a) for q,a in calibrated.items()}))
if __name__=='__main__':
    for i,(name,path) in enumerate([('ZL',st.ZL),('IT',st.IT)]):
        obj=run(path,st.SEED+3000+i)
        print(name,obj['calibrated']['temperature'],obj['calibrated']['overall'],flush=True)
        st.save('palette_'+name+'.json',obj)
