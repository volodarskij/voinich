#!/usr/bin/env python3
"""Exploratory randomization conditional on quire, metadata and exact stem."""
from experiment import collect,save,K,SEED,np,defaultdict,D
B=4999

def analyze(variant,book,join):
    data=collect(book,join)
    y=np.array([x.k for x in data],dtype=np.int8)
    byside=defaultdict(list)
    strata=defaultdict(list)
    for i,x in enumerate(data):
        byside[x.side].append(i)
        meta=tuple(t[1] for t in x.features[0])
        strata[x.q,meta,x.stem].append(i)
    p=np.zeros((len(data),K))
    variable=defaultdict(list)
    for ix in strata.values():
        p[ix]=np.bincount(y[ix],minlength=K)/len(ix)
        if np.unique(y[ix]).size>1: variable[len(ix)].append(ix)
    variable=[np.asarray(z) for z in variable.values()]
    table=[('side','quire','N','changeable','observed','expected','excess_rate')]
    all_a=[]; all_b=[]; sizes=[]; observed=[]; expected=[]; movable=[]; labels=[]
    for side,ix in byside.items():
        pairs=[(i,j) for n,i in enumerate(ix) for j in ix[:n]
               if data[i].line!=data[j].line and data[i].stem[-1:]!=data[j].stem[-1:]]
        if not pairs: continue
        a,b=np.array(pairs).T
        same=(p[a]*p[b]).sum(1)
        obs=(y[a]==y[b]).sum()
        change=((same>1e-8)&(same<1-1e-8)).sum()
        q=data[ix[0]].q
        table.append((side,q,len(a),change,obs,same.sum(),(obs-same.sum())/len(a)))
        all_a.append(a); all_b.append(b); labels.append(q)
        sizes.append(len(a)); observed.append(obs); expected.append(same.sum()); movable.append(change)
    if variant=='ZL': save('sides',table)
    q=np.array(labels)
    n=np.array(sizes); obs=np.array(observed); exp=np.array(expected)
    a=np.concatenate(all_a); b=np.concatenate(all_b)
    start=np.cumsum(n)-n
    gen=np.random.default_rng(SEED)
    null=[]
    for i in range(0,B,64):
        batch=min(64,B-i)
        tab=np.broadcast_to(y,(batch,len(y))).copy()
        for inds in variable:
            indices=np.argsort(gen.random((batch,*inds.shape)),axis=-1)
            tab[:,inds]=np.take_along_axis(y[inds][None,:,:],indices,axis=-1)
        null.append(np.add.reduceat(tab[:,a]==tab[:,b],start,axis=1,dtype=np.int32))
    draws=np.concatenate(null)
    out=[('sample','weight','sides','pairs','changeable','match','expected','excess','lo','hi','p_two')]
    for subset,sel in [('all',q!='!'),('exceptT',q!='T'),('T',q=='T')]:
        for weight,c in [('pairs',sel/n[sel].sum()),('sides',sel/n/sel.sum())]:
            real=obs@c; mean=exp@c; sims=draws@c
            lo,hi=np.percentile(sims,[2.5,97.5])
            assert abs(sims.mean()-mean)<5*sims.std()/np.sqrt(B)
            out.append((subset,weight,sel.sum(),n[sel].sum(),np.array(movable)[sel].sum(),real,mean,real-mean,lo,hi,
                        (1+sum(abs(sims-mean)>=abs(real-mean)-1.e-12))/(B+1)))
    return out

if __name__=='__main__':
    combined=[]
    for args in [('ZL','ZL',False),('IT','IT',False),('join','ZL',True)]:
        out=analyze(*args)
        if not combined: combined=[('variant',*out[0])]
        combined.extend((args[0],*r) for r in out[1:])
    save('side_null',combined)
