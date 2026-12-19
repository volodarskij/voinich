#!/usr/bin/env python3
"""Randomize k preserving the complete length table within each side and stem."""
from experiment import collect,save,SEED,np,defaultdict,D
B=9999
def test(data,variant,contrast=False):
    if contrast:
        data=[x for x in data if 1<=x.k<=2]
    gen=np.random.default_rng(SEED)
    groups=defaultdict(list)
    for i,x in enumerate(data):
        groups[x.side,x.stem].append(i)
    ix=np.array([i for i in range(1,len(data)) if data[i].line==data[i-1].line and data[i].stem!=data[i-1].stem])
    q=np.array([data[i].q for i in ix])
    a,b=ix-1,ix
    y=np.array([x.k for x in data],dtype=np.int8)
    prob=np.zeros((len(data),4))
    varying=defaultdict(list)
    for inds in groups.values():
        prob[inds]=np.bincount(y[inds],minlength=4)/len(inds)
        if np.unique(y[inds]).size>1: varying[len(inds)].append(inds)
    varying=[np.asarray(z) for z in varying.values()]
    p=(prob[a]*prob[b]).sum(1)
    flexible=(p>1e-8)&(p<1-1e-8)
    obs=y[a]==y[b]
    assert np.allclose(p[~flexible],obs[~flexible])
    masks={'all':a>=0,'exceptT':q!='T','d':np.array([data[i].stem=='d' for i in ix]),
           'adjacent':np.array([data[i].index==data[i-1].index+1 for i in ix])}
    null=defaultdict(list)
    for st in range(0,B,250):
        n=min(250,B-st)
        tab=np.broadcast_to(y,(n,len(y))).copy()
        for inds in varying:
            indices=np.argsort(gen.random((n,*inds.shape)),axis=-1)
            tab[:,inds]=np.take_along_axis(y[inds][None,:,:],indices,axis=-1)
        vals=tab[:,a]==tab[:,b]
        for sub,mask in masks.items():
            null[sub].append(vals[:,mask].sum(1))
    for sub,mask in masks.items():
        draws=np.concatenate(null[sub])
        assert len(draws)==B
        truth=obs[mask].sum()
        lo,hi=np.percentile(draws,[2.5,97.5])
        expected=p[mask].sum()
        rows.append((variant,sub,mask.sum(),sum(flexible&mask),truth,expected,lo,hi,
                     (truth-expected)/mask.sum(),(1+(draws>=truth).sum())/(B+1),
                     (1+(abs(draws-expected)>=abs(truth-expected)).sum())/(B+1)))
    if variant=='ZL':
        save('pairs',[('side_line','left_index1','right_index1','left_stem','right_stem','left_k','right_k',
                       'same','expected','can_change')]+[
            (data[i].line,data[j].index+1,data[i].index+1,data[j].stem,data[i].stem,
             y[j],y[i],int(obs[z]),p[z],int(flexible[z])) for z,(i,j) in enumerate(zip(b,a))])
        save('pairs_quire',[('quire','N','changeable','observed','expected','excess')]+[
            (z,(q==z).sum(),((q==z)&flexible).sum(),obs[q==z].sum(),p[q==z].sum(),(obs[q==z]-p[q==z]).sum())
             for z in sorted(set(q))])
if __name__=='__main__':
    rows=[('variant','sample','N','changeable','observed','expected','lo','hi','excess_rate','p_more','p_two')]
    for label,book,join in (('ZL','ZL',False),('IT','IT',False),('join','ZL',True),('ZL12','ZL',False)):
        test(collect(book,join),label,label=='ZL12')
    save('permutation',rows)
