"""Audit the selection, balancing and reported effects without resampling."""
import csv
from collections import defaultdict
import run as r
import numpy as np

def check(ed,t):
    d=r.getdata(ed,t)
    g,p,ok=r.marginals(d,t,False)
    v=r.construct(d,r.pairs(d),ok,False)
    a,b,dist,ln,para,page,kind=v
    assert (g[a]!=g[b]).all()
    assert np.all((dist>=1)&(dist<=96))
    assert len(np.unique(a*len(g)+b))==len(a)
    assert len(np.unique(d['id']))==len(d['id'])
    y=d['y']
    cnt=np.zeros((g.max()+1,p.shape[1]))
    np.add.at(cnt,(g,y),1)
    assert np.allclose(p,(cnt/cnt.sum(1,keepdims=True))[g])
    assert np.all(ok==(cnt.max(1)<cnt.sum(1))[g])
    # Equivalent expansion without one-hot vectors.
    values=(y[a]==y[b])-p[a,y[b]]-p[b,y[a]]+(p[a]*p[b]).sum(1)
    with open(r.HERE/'contrasts.tsv') as f:
        output={u['boundary']:u for u in csv.DictReader(f,delimiter='\t')
                if u['edition']==ed and u['task']==r.TAGS[t]}
    for z,boundary in enumerate(r.KEYS):
        idx,w=r.match(d,v,z)
        assert np.all(kind[idx]==z+(w<0).astype(int))
        assert np.all(dist[idx]<=[8,32,96,96][z])
        assert np.all(d['block'][a[idx]]==d['block'][b[idx]])
        if z<3: assert np.all(d['style'][a[idx]]==d['style'][b[idx]])
        if z==0: assert np.all((ln[idx]<=1)&(para[idx]==0))
        if z==1: assert np.all((ln[idx]>=1)&(para[idx]<=1)&(page[idx]==0))
        if z==2: assert np.all((para[idx]>=1)&(para[idx]<=3))
        if z==3: assert np.all(page[idx]==1)
        groups=defaultdict(float)
        for j,weight in zip(idx,w):
            groups[(dist[j],d['block' if z==3 else 'style'][a[j]],
                    ln[j] if z in (1,2) else None,para[j] if z==2 else None)]+=weight
        assert max(abs(x) for x in groups.values())<1e-8
        res=output[boundary]
        assert int(res['n_within'])==sum(w>0)
        assert int(res['n_across'])==sum(w<0)
        assert abs(values[idx]@w/w[w>0].sum()-float(res['delta']))<=1e-8
    print(ed,r.TAGS[t],'OK')
for ed in ('ZL','IT'):
    for t in (0,1):check(ed,t)
