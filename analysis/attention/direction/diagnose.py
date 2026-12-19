from predict import *
from corpus import pages

def external(ed):
    seq=[]
    for p in pages(ed):
        if p['q']=='T':continue
        for line in p['lines']:
            w=line['words']
            for i in range(1,len(w)-2):
                if w[i] and w[i+1] and w[i]!=w[i+1]:
                    seq.append(dict(a=w[i],b=w[i+1],page=p['id']))
    return seq

def unseen(train,test):
    keys={tuple(sorted([r['a'],r['b']])) for r in train}
    return [r for r in test if tuple(sorted([r['a'],r['b']])) not in keys]

def analyze(ed):
    rng=np.random.default_rng(59174)
    raw,leaves=read(ed)
    rows=[r for r in raw if r['d']==1]
    out=[]
    for f in leaves+['outside']:
        external_fit=f=='outside'
        train=external(ed) if external_fit else [r for r in rows if r['leaf']!=f]
        test=unseen(train,rows if external_fit else [r for r in rows if r['leaf']==f])
        assert not {r['page'] for r in train} & {r['page'] for r in test}
        test=[dict(r,source='outside' if external_fit else 'T') for r in test]
        random=[dict(a=r['b'],b=r['a']) if swap else r for swap,r in zip(rng.integers(2,size=len(train)),train)]
        for model,k in [('form',6),('single',7),('joint',10),('random',10)]:
            prob=fit(random if model=='random' else train,test,k)
            for r,p in zip(test,prob):r[model]=p
        out+=test
    write(D/f'{ed}_check.tsv',out)
    stats=[]
    idx=np.random.default_rng(9118).integers(len(leaves),size=(19999,len(leaves)))
    for src in ('T','outside'):
        rr=[r for r in out if r['source']==src]
        filters=dict(all=lambda a,b:True,no_qy=lambda a,b:all(not w.startswith('q') and not w.endswith('y') for w in (a,b)),
                     min2=lambda a,b:min(len(a),len(b))>=2)
        for group,rule in filters.items():
            sample=[r for r in rr if rule(r['a'],r['b'])]
            f=[leaves.index(r['leaf']) for r in sample]
            for k in ('form','single','joint','random'):
                p=np.array([r[k] for r in sample])
                ref='single' if k=='joint' else 'form'
                d=np.log2(p/np.array([r[ref] for r in sample]))
                v=np.bincount(f,weights=d)
                boots=v[idx].sum(1)/np.bincount(f)[idx].sum(1)
                lo,hi=np.quantile(boots,[.025,.975])
                stats.append(dict(ed=ed,train=src,group=group,n=len(sample),model=k,
                     acc=np.where(abs(p-.5)<1e-12,.5,(p>.5)*1.).mean(),bits=-np.log2(p).mean(),
                     ref=ref,gain=d.mean(),lo=lo,hi=hi,wins=int((v>0).sum())))
    return stats

if __name__=='__main__':write(D/'diagnosis.tsv',analyze('ZL')+analyze('IT'))
