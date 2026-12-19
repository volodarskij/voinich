"""Reproduce the grouped sign reversals explicitly and audit output tables."""
import csv
import run as r
import numpy as np

def verify_refit():
    ps=r.pages('ZL')
    orig=r.actual(ps)
    qnames=sorted({p['q'] for p in ps})
    q=np.array([qnames.index(p['q']) for p in ps])
    fold=np.array([next(i for i,s in enumerate(r.FOLDS) if p['q'] in s) for p in ps])
    x=r.getmatrix(ps,orig)-r.getmatrix(ps,r.shuffle(orig,0))
    margins,parts,coef,influence=r.learn(x,fold,q)
    rng=np.random.default_rng(12878)
    for _ in range(10):
        signs=rng.choice([-1.,1.],size=len(qnames))
        swapped=x*signs[q,None]
        explicit=np.zeros(len(q))
        for f in range(4):
            test=fold==f
            train=~test
            scale=(swapped[train]**2).mean(axis=0)**.5
            z=swapped/np.where(scale>r.TOL,scale,np.inf)
            a=z[train]
            a=np.vstack([a,-a,np.eye(a.shape[1])*np.sqrt(2*len(a))])
            target=np.r_[np.ones(train.sum()),-np.ones(train.sum()),np.zeros(z.shape[1])]
            weights=np.linalg.lstsq(a,target,rcond=None)[0]
            explicit[test]=z[test]@weights
        assert np.allclose(explicit,(influence@signs)*signs[q],rtol=0,atol=1e-10)
    print('10 explicit refits OK')

def load(name):
    with open(r.HERE/(name+'.tsv')) as f:
        return list(csv.DictReader(f,delimiter='\t'))

def verify_outputs():
    scores={}
    for s in load('scores'):
        key=(s['edition'],s['model'])
        assert s['quire'] in s['fold'] and s['fold'] in r.FOLDS
        scores.setdefault(key,[]).append(s)
    summary=load('summary')
    assert len(summary)==4*len(scores)
    for row in summary:
        key=(row['edition'],row['model'])
        data=scores[key]
        assert len(data)==203*6
        assert len({(d['page'],d['seed']) for d in data})==203*6
        assert len({(d['page'],d['quire'],d['fold']) for d in data})==203
        marks=r.to_marks(np.array([float(d[row['method']]) for d in data]))
        assert abs(float(row['accuracy'])-marks.mean())<1e-9
        if row['method']=='all':
            assert np.array_equal(marks,[float(d['mark']) for d in data])
        if key[1]=='identity' or (key[1]=='shuffle' and row['method']=='composition'):
            assert (marks==.5).all()
    print(len(scores),'model/edition groups OK')

if __name__=='__main__':
    verify_refit()
    verify_outputs()
