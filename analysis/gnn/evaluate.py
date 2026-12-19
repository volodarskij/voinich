"""Held-out continuation rankings; deterministic ties and physical-leaf bootstrap."""
from common import *
from collections import Counter,defaultdict

METHODS=['freq','pair','reference',*VARIANTS]
def normalize(p):
    return p/p.sum(-1,keepdims=True)
def load(ed):
    with np.load(OUT/f'{ed}.npz') as z:
        assert words()==z['words'].tolist()
        train=z['train']
        assert np.array_equal(train,counts(samples(ed,'train')))
        assert np.array_equal(train,z['folds'].sum(0))
        reps={name:normalize(z[name]) for name in VARIANTS}
    with np.load(D/f'reference/{ed}.npz') as z:
        assert words()==z['words'].tolist()
        ref=z['prob']
    freq=normalize(train.sum(0)+.5)
    mats=dict(freq=np.tile(freq,(len(freq),1)),pair=normalize(train+20*freq),reference=ref)
    mats.update({k:v.mean(axis=0) for k,v in reps.items()})
    for p in mats.values():
        assert np.min(p)>0 and np.allclose(p.sum(1),1)
    return train,mats,reps
def rank(p,eligible):
    q=np.where(eligible,p,0.)
    n=q.shape[1]
    # Evaluate each tie as the expected score over equal-probability orderings.
    greater=(q[:,None,:]>q[:,:,None]).sum(2)
    tied=(q[:,None,:]==q[:,:,None]).sum(2)
    def hit(k):return np.minimum(1,np.maximum(0,k-greater)/tied)
    harmonic=np.r_[0.,np.cumsum(1./np.arange(1,n+1))]
    rr=(harmonic[greater+tied]-harmonic[greater])/tied
    price=-np.log2(np.where(eligible,normalize(q),1.))
    return dict(bits=price,hit1=hit(1),hit10=hit(10),mrr=rr,rank=greater+(tied+1)/2)
def filters(train):
    return dict(all=np.ones_like(train,bool),new=train==0,strict=(train+train.T)==0)
def scores(ed,summary,byseed,byleaf,arcs):
    train,mats,reps=load(ed)
    vocab=words()
    obs=list(samples(ed,'test'))
    test=counts(obs)
    assert len(obs)=={'ZL':1969,'IT':2366}[ed]
    leaves,which=np.unique([r['leaf'] for r in obs],return_inverse=True)
    assert len(leaves)==12
    locations=defaultdict(list)
    for r in obs:locations[r['src'],r['dst']].append(r['id']+':'+str(r['pos'])+('?' if r['cut']==',' else ''))
    bypair={k:dict(ed=ed,left=vocab[k[0]],right=vocab[k[1]],train=int(train[k]),reverse=int(train.T[k]),
                 test=int(test[k]),leaves=len({leaf(a) for a in v}),addresses=' '.join(v)) for k,v in sorted(locations.items())}
    a,b=np.array([(r['src'],r['dst']) for r in obs]).T
    sure=np.array([r['cut']=='.' for r in obs])
    draws=np.random.default_rng(4526).integers(len(leaves),size=(19999,len(leaves)))
    for scope,mask in filters(train).items():
        metrics={method:rank(p,mask) for method,p in mats.items()}
        for key,row in bypair.items():
            if mask[key]:
                for method,m in metrics.items():
                    row[scope+'_'+method]=m['rank'][key]
            else:
                for method in metrics:row[scope+'_'+method]=''
        keep=mask[a,b]
        for method in VARIANTS:
            for seed,q in zip(SEEDS,reps[method]):
                r=rank(q,mask)
                byseed.append(dict(ed=ed,scope=scope,method=method,seed=seed,
                     **{k:v[a,b][keep].mean() for k,v in r.items()}))
        for unit,sel in [('events',keep),('certain',keep&sure),('unique',keep)]:
            wt=sel.astype(float)
            if unit=='unique':wt/=test[a,b]
            den=np.bincount(which,wt)
            assert (den>0).all()
            pool={name:{k:np.bincount(which,v[a,b]*wt) for k,v in m.items()} for name,m in metrics.items()}
            for method,values in pool.items():
                stats=dict(ed=ed,scope=scope,unit=unit,method=method,n=round(den.sum()),
                           **{k:v.sum()/den.sum() for k,v in values.items()})
                for k,sign in [('bits',1),('hit10',-1)]:
                    gap=(values[k]-pool['full'][k])*sign
                    stats[k+'_gain']=gap.sum()/den.sum()
                    lo=hi=wins=''
                    if unit!='unique':
                        curve=gap[draws].sum(1)/den[draws].sum(1)
                        lo,hi=np.quantile(curve,[.025,.975]);wins=int((gap>0).sum())
                    stats.update({k+'_lo':lo,k+'_hi':hi,k+'_wins':wins})
                summary.append(stats)
                if unit=='events':
                    for j,f in enumerate(leaves):
                        byleaf.append(dict(ed=ed,scope=scope,method=method,leaf=f,n=int(den[j]),
                                        **{k:v[j]/den[j] for k,v in values.items()}))
    arcs.extend(bypair.values())
    np.savez_compressed(OUT/f'predict_{ed}.npz',words=np.array(vocab),train=train,test=test,**mats)

def main():
    reports=[[] for k in range(4)]
    for ed in EDS:scores(ed,*reports)
    for file,rr in zip(['scores','seeds','leaves','arcs'],reports):write(OUT/f'{file}.tsv',rr)
if __name__=='__main__':main()
