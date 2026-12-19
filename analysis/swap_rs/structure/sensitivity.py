"""Exploratory checks after the planned analysis. Uses existing TSV files."""
import csv
from collections import defaultdict, Counter
import numpy as np
from structure import HERE, SEED, N, write, data, permutations, scan


def read(name):
    with (HERE/name).open(encoding='utf8') as f:
        return list(csv.DictReader(f,delimiter='\t'))


def test(mode):
    rows,pages=data(mode)
    rng=np.random.default_rng(SEED+1)
    weights=defaultdict(Counter)
    matches=[r for r in read('all_distances.tsv') if r['mode']==mode]
    for r in matches:
        p=r['page']
        i,j=(pages[p].index(r['line'+s]) for s in '12')
        assert j-i==int(r['distance'])
        weights[p][i,j,r['match']]+=1
    # Alternative direct count, including candidate transitions with zero hits.
    def count(name):
        w=rows[name][1]
        return Counter((a,b) for a,b in zip(w,w[1:]) if a and b and a!=b)
    for p,names in pages.items():
        for i,(l,r) in enumerate(zip(names,names[1:])):
            u,v=count(l),count(r)
            assert sum(n*v[b,a] for (a,b),n in u.items())==weights[p][i,i+1,'R']
            assert sum(n*v[a,b] for (a,b),n in u.items())==weights[p][i,i+1,'D']
    out=[]
    for subset,size in (("no_f84",0),("no_f84",5),("all",0)):
        sim=np.zeros((2,2,N),dtype=int)
        obs=np.zeros((2,2),dtype=int)
        nt=0
        for p,w in weights.items():
            if subset=='no_f84' and p.startswith('f84'): continue
            names=pages[p]
            n=len(names)
            b=size or n
            rank=np.hstack([permutations(rng,range(i,min(n,i+b))) for i in range(0,n,b)])
            ok=np.array([int(y.split('.')[1])==int(x.split('.')[1])+1 for x,y in zip(names,names[1:])])
            nt+=sum(ok)
            for (i,j,k),weight in w.items():
                c='RD'.index(k)
                near=abs(rank[:,i]-rank[:,j])==1
                sim[0,c]+=weight*near
                sim[1,c]+=weight*(near & ok[np.minimum(rank[:,i],rank[:,j])])
                if j==i+1:
                    obs[0,c]+=weight
                    obs[1,c]+=weight*ok[i]
        for k,sub in enumerate(('P','consecutive_numbers')):
            a,d=obs[k]
            x,y=sim[k]
            def tail(values): return (1+values.sum())/(N+1)
            valid=x+y>0
            assert a+d and valid.any()
            share_p=(1+((x*d>=a*y)&valid).sum())/(1+valid.sum())
            out.append([mode,subset,sub,size or 'page',nt if k else sum(len(ns)-1 for p,ns in pages.items() if subset=='all' or not p.startswith('f84')),
                        a,d,round(x.mean(),5),round(y.mean(),5),tail(x>=a),tail(y>=d),round(a/(a+d),6),round((x[valid]/(x[valid]+y[valid])).mean(),6),N-valid.sum(),share_p])
    return out


if __name__=='__main__':
    write('sensitivity.tsv','mode subset edges block transitions R D R_mean D_mean p_R p_D R_share mean_share zero_denoms p_R_share',
          sum((test(m) for m in scan.MODES),[]))
