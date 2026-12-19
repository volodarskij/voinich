"""Supervised calibration of bidirectional, pre-letter gates on the spaces of the training quires."""
from analyze import *
from probe.run import contexts,folds,features
import re
import torch
from torch.nn import functional as F
torch.set_num_threads(1)
torch.use_deterministic_algorithms(True)

def joints(ed,part):
    g=Corpus(ed,part,'fwd')
    rows=[];ix=[];codes=[];leaf=[]
    for i,(r,q) in enumerate(zip(g.rows,g.gold)):
        line=r['text'];s=b'\0\0'+line.encode()+b'\0\0'
        values=np.full(len(line)-1,'-')
        idx=np.cumsum([len(x) for x in q['words'].split()])[:-1]-1
        values[idx]=list(q['cuts'])
        codes.extend(values)
        leaf.extend([re.match('f[0-9]+',r['id']).group()]*len(values))
        for t in range(1,len(line)):
            # gap after t letters. Left prefix ends at t-1; right suffix begins at t.
            rows.append(s[t-1:t+2][::-1]+s[t+2:t+5])
            ix.append(g.pos[i]+t)
    window=np.frombuffer(b''.join(rows),dtype=np.uint8).reshape(-1,2,3)
    ix=np.array(ix)
    banks=[]
    for direction in ('fwd','rev'):
        for seed in SEEDS:
            gate=collect(ed,part,direction,seed)['gate'].astype('d')
            banks.append(features(gate[ix if direction=='fwd' else ix-1]))
    assert (np.array(list(ABC))[g.y[ix-1]]==window[:,0,0].view('S1').astype('U')).all()
    assert (np.array(list(ABC))[g.y[ix]]==window[:,1,0].view('S1').astype('U')).all()
    return np.column_stack(banks),window,np.array(codes),np.array(leaf),g

def frequency(grid,targets,train):
    vals={}
    for (l,r),(first,ids) in grid.items():
        parents=([(l-1,r)] if l else [])+([(l,r-1)] if r else [])
        if not parents:
            vals[l,r]=np.array([(targets[train].sum()+1)/(len(train)+2)])
            continue
        mu=sum(vals[k][grid[k][1][first]] for k in parents)/len(parents)
        key=ids[train]
        vals[l,r]=(12*mu+np.bincount(key,weights=targets[train],minlength=len(mu)))/(12+np.bincount(key,minlength=len(mu)))
    return {k:vals[k][grid[k][1]] for k in [(1,1),(2,2),(3,3)]}

def logistic(features,targets,offset):
    n=len(targets)
    xx=features-features[:n].mean(0)
    X=torch.tensor((xx/np.maximum(xx[:n].std(0),.0001)).clip(-8,8))
    X=torch.column_stack((X,torch.ones(len(X))))
    y=torch.tensor(targets,dtype=torch.double)
    base=torch.tensor(offset,dtype=torch.double)
    w=torch.zeros(X.shape[1],dtype=torch.double,requires_grad=True)
    opt=torch.optim.LBFGS([w],max_iter=150,line_search_fn='strong_wolfe',tolerance_change=1e-11)
    def closure():
        opt.zero_grad()
        loss=F.binary_cross_entropy_with_logits(base[:n]+X[:n]@w,y)+.0005*w[:-1].square().sum()
        loss.backward()
        return loss
    opt.step(closure)
    closure()
    assert w.grad.abs().max().item()<1e-4
    return (base[n:]+X[n:]@w.detach()).sigmoid().numpy()

def test(ed,control=False):
    a,aw,ay,af,_=joints(ed,'train')
    b,bw,by,bf,g=joints(ed,'test')
    tr=ay!='-';te=by!='-'
    grid=contexts(np.concatenate([aw,bw]))
    x=np.vstack([a,b])
    folds_tr=folds(af)
    probs={k:np.full(len(x),np.nan) for k in [(1,1),(2,2),(3,3)]}
    for block in [*range(5),None]:
        fit=np.flatnonzero(folds_tr!=block) if block is not None else np.arange(len(tr))
        val=np.flatnonzero(folds_tr==block) if block is not None else np.arange(len(a),len(x))
        assert not np.intersect1d(fit,val).size
        for k,q in frequency(grid,tr,fit).items():probs[k][val]=q[val]
    assert all(np.isfinite(v).all() for v in probs.values())
    p=probs[3,3]
    pred={'prior':np.full(len(b),tr.mean()),'gates':logistic(x,tr,np.zeros(len(x))),
          'left':logistic(x[:,:24],tr,np.zeros(len(x))),'right':logistic(x[:,24:],tr,np.zeros(len(x))),
          **{'local'+str(l):v[len(tr):] for (l,r),v in probs.items()},
          'combined':logistic(x,tr,np.log(p)-np.log1p(-p))}
    if control:
        from controls import bank
        r=bank(ed,'train')
        s=bank(ed,'test')
        for k in r:
            xx=np.vstack([r[k],s[k]])
            pred[k]=logistic(xx,tr,np.zeros(len(x)))
            pred[k+'_local3']=logistic(xx,tr,np.log(p)-np.log1p(-p))
    losses={k:-np.log2(np.where(te,v,1-v)) for k,v in pred.items()}
    leave,j=np.unique(bf,return_inverse=True)
    assert len(leave)==12
    idx=np.random.default_rng(74653).integers(12,size=(19999,12))
    stats=[]
    for scope in ['all','skip_commas']:
        keep=np.ones(len(b),dtype=bool) if scope=='all' else by!=','
        den=np.bincount(j[keep]);gold=te[keep]
        for k,value in pred.items():
            cut=value[keep]>=.5
            difference=losses['combined' if control else 'local3'][keep]-losses[k][keep]
            sums=np.bincount(j[keep],weights=difference)
            shared=int((cut&gold).sum())
            stats.append(dict(ed=ed,scope=scope,method=k,n=int(keep.sum()),actual=int(gold.sum()),pred=int(cut.sum()),
                hits=shared,precision=shared/cut.sum() if cut.sum() else 0.,recall=shared/gold.sum(),
                f1=2*shared/(cut.sum()+gold.sum()),bits=losses[k][keep].mean(),gain=difference.mean(),
                **interval(sums[idx].sum(1)/den[idx].sum(1)),wins=int((sums>0).sum())))
    ends=np.r_[0,(g.n-1).cumsum()]
    if control:return stats
    np.savez_compressed(D/f'out/{ed}_cuts.npz',ends=ends,**pred)
    return stats

if __name__=='__main__':
    import sys
    control='--control' in sys.argv
    write(D/('out/cuts_control.tsv' if control else 'out/cuts.tsv'),test('ZL',control)+test('IT',control))
