from extended import *
from math import isclose

def check():
    a=load(D/'extended-samples.tsv')
    lines=load(D/'extended-lines.tsv')
    src=[r for r in read('ZL') if r.kind=='P0']
    assert len(lines)==len(src)
    for r,t in zip(src,lines):
        s=t['extended'].replace('[ch?]','ch').replace('[sh?]','sh').replace('[C0]','ch')
        for i in [1,2,3]:s=s.replace(f'[C{i}]','sh')
        assert r.name==t['line'] and s==''.join((w or '?')+(r.cuts[i] if i<len(r.cuts) else '') for i,w in enumerate(r.words))
    cv=load(D/'cv-prediction.tsv')
    folds=load(D/'cv-prediction-folds.tsv')
    for r in cv:
        part=[v for v in folds if all(v[k]==r[k] for k in ('subset','target','feature'))]
        assert int(r['N'])==sum(int(v['N']) for v in part)
        assert isclose(sum(float(v['gain'])*int(v['N']) for v in part)/int(r['N']),float(r['gain']),abs_tol=1e-10)
    rng=np.random.default_rng(42)
    out=[]
    for sign in ['e','o']:
        for keys in [[],['page'],['page','opening','initial']]:
            g=defaultdict(list)
            for r in a:g[tuple(r[k] for k in keys)].append((r['page'],int(r['joined']),int(r['sign']==sign)))
            groups=defaultdict(list)
            n=0
            for v in g.values():
                x,y=([z for p,c,z in v if c==k] for k in [0,1])
                if x and y:
                    w=len(x)*len(y)/len(v)
                    n+=len(v)
                    groups[v[0][0]].append(w*np.array([1,np.mean(x),np.mean(y)]))
            t=np.array([np.sum(v,axis=0) for v in groups.values()])
            val=t.sum(0)/t[:,0].sum()
            sample=rng.multinomial(len(t),np.full(len(t),1/len(t)),size=4999)@t
            low,high=np.quantile((sample[:,2]-sample[:,1])/sample[:,0],[.025,.975])
            out.append(dict(sign=sign,match='+'.join(keys) or 'none',N=n,pages=len(t) if keys else '',separate=val[1],joined=val[2],diff=val[2]-val[1],low=low if keys else '',high=high if keys else ''))
    write(D/'page-check.tsv',out)

if __name__=='__main__':check()
