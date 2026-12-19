from data import *
import csv
import numpy as np
def pval(v):
    a=np.zeros(1)
    for x in v: a=np.hstack((a+x,a-x))
    return (a>=sum(v)-1e-12).mean()
with open(root/'summary.csv','w') as f,open(root/'blocks.csv','w') as g,open(root/'examples.tsv','w') as h:
    tab=csv.writer(f);blocks=csv.writer(g); ex=csv.writer(h,delimiter='\t')
    tab.writerow('db task model n blocks acc bits delta_B p_bits p_delta_B pos_blocks delta_S p_delta_S'.split())
    blocks.writerow('db task model q n acc bits delta_B delta_S'.split())
    for db in ['ZL','IT','LAT','NULL']:
        data=list(csv.DictReader(open(root/f'{db}.tsv'),delimiter='\t'))
        if db=='ZL':ex.writerow(list(data[0]))
        for t in ('edge','equal'):
            subset=[r for r in data if r[t]=='1']
            assert len(set(r['id'] for r in subset))==len(subset)
            for r in subset:
                w=r['words'].split();i=int(r['i']);j=int(r['j'])
                p,e,s=pairs(w)
                assert (i,j) in e
                if t=='equal':assert (i,j) in s
            q,idx=np.unique([r['q'] for r in subset],return_inverse=True)
            def agg(x):return np.bincount(idx,weights=x)
            def logits(m):return np.array([float(r[m]) for r in subset])
            def bits(m):return 1-np.logaddexp(0,-logits(m))/np.log(2)
            n=np.bincount(idx)
            for m in ('B','F','S','W'):
                a=.5+.5*np.sign(logits(m)); b=bits(m); d=b-bits('B'); ds=b-bits('S')
                row=[db,t,m,len(subset),len(q),a.mean(),b.mean(),d.mean(),pval(agg(b)),pval(agg(d)),sum(agg(d)>0),ds.mean(),pval(agg(ds))]
                tab.writerow(row)
                if m in ('B','F'):print(*[round(x,5) if isinstance(x,float) else x for x in row])
                for x in zip(q,n,agg(a)/n,agg(b)/n,agg(d)/n,agg(ds)/n):blocks.writerow([db,t,m,*x])
            z=sorted(subset,key=lambda r:float(r['F']))
            for r in z[:3]+z[-3:]:ex.writerow(list(r.values()))
