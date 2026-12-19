"""Poison future inputs, verify masking, shuffle and page isolation, check the frozen experts."""
from assess import *

@torch.no_grad()
def check():
    for ed in CASES:
        data=Batch(fetch(ed))
        tested=[]
        for fold in data.folds:
            train,test=data.split(fold)
            assert not set(data.leaves[train])&set(data.leaves[test])
            tested.extend(test)
            nets=restored(ed,fold)
            for i in test:
                v=data.idx[i]
                x=data.x[i:i+1,:len(v)-1]
                for k,nnets in nets.items():
                    p,w=predict(nnets,x)
                    assert not np.triu(w,1).any()
                    if k=='last': assert (w[0]==np.eye(x.shape[1])).all()
                    t=x.shape[1]//2
                    poison=x.clone()
                    poison[:,t+1:]=100.0
                    q,_=predict(nnets,poison)
                    assert np.array_equal(q[:,:t+1],p[:,:t+1])
                    before,_=predict(nnets,x[:,:t+1])
                    assert np.allclose(before,p[:,:t+1],atol=2e-6)
                    z=x.clone()
                    z[:,:-1]=z[:,:-1].flip(1)
                    if k=='last':z[:,:-1]=77.
                    if k!='order':
                        swap,_=predict(nnets,z)
                        assert np.allclose(swap[:,-1],p[:,-1],atol=2e-6)
                    both,_=predict(nnets,torch.cat([x,poison]))
                    assert np.allclose(both[0],p[0],atol=2e-6)
                for j,idx in enumerate(v[1:]):
                    assert np.allclose(data.y[i,j],data.rows[idx]['emit'])
                    e=np.array(data.rows[v[j]]['emit'])
                    assert np.allclose(data.x[i,j],np.exp(e-np.logaddexp.reduce(e)))
        assert sorted(tested)==list(range(23))
        if ed in CASES[:2]:
            ps=[p for p in pages(ed) if p['q']=='T']
            # No T used to refit a lower state here. Recompute likelihoods in isolation.
            model=choose(ed,0)
            for p in [ps[0],ps[-1]]:
                pack=Pack([p],lower(ed,0))
                effects=evidence(pack,model['b'])
                for j,r in enumerate(r for r in data.rows if r['page']==p['id']):
                    a,b=pack.ptr[j:j+2]
                    assert np.allclose(effects[a:b].sum(0),r['emit'],atol=2e-5)
                    assert np.allclose(effects[a:pack.ten[j]].sum(0),r['first'],atol=2e-5)
        print(ed,'causal checks passed')
if __name__=='__main__':check()
