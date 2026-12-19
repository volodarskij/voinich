"""Symmetric two-choice experiments using unseen leaves, with and without word junctions."""
from collections import Counter
import sys
from pathlib import Path
import numpy as np
import torch
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'slots'))
from test_slots import read_paras, write
torch.set_num_threads(1)
torch.use_deterministic_algorithms(True)

def features(a,b):
    return [('length',len(a)),('word',a),('p1',a[:1]),('p2',a[:2]),('s1',a[-1:]),('s2',a[-2:])] + [
        ('join',i,j,a[-i:],b[:j]) for i in [1,2] for j in [1,2]]

def read(ed):
    groups,_,leaves=read_paras(ed)
    trials=[]
    for (f,page,para),lines in groups.items():
        for l in lines:
            words=l['words']
            for gap in (1,3):
                for i in range(1,len(words)-1-gap):
                    a,b=words[i],words[i+gap]
                    if a and b and a!=b:
                        trials.append(dict(leaf=leaves[f],page=page,para=para,line=l['id'],slot=i+1,d=gap,a=a,b=b))
    return trials,leaves

def fit(train,test,k):
    # Build every vocabulary from training only. An absent feature maps to index 0.
    vocab={}
    def encode(data,learn):
        x=[]
        for r in data:
            a,b=r['a'],r['b']
            ids=[]
            for l,h in [(a,b),(b,a)]:
                keys=features(l,h)[:k]
                ids.append([vocab.setdefault(key,len(vocab)+1) if learn else vocab.get(key,0) for key in keys])
            x.append(ids)
        return torch.tensor(x)
    X,Y=encode(train,True),encode(test,False)
    w=torch.zeros(len(vocab)+1,requires_grad=True,dtype=torch.float64)
    def logit(x):
        return (w[x[:,0]]-w[x[:,1]]).sum(-1)
    opt=torch.optim.LBFGS([w],max_iter=150,line_search_fn='strong_wolfe',tolerance_change=1e-10)
    def closure():
        opt.zero_grad()
        loss=torch.nn.functional.softplus(-logit(X)).sum()+5*w.square().sum()
        loss.backward()
        return loss
    opt.step(closure)
    closure()
    assert w[0].item()==0 and w.grad.abs().max().item()<.002
    with torch.no_grad():
        p=logit(Y).sigmoid()
        assert torch.allclose(1-p,logit(Y.flip(1)).sigmoid())
    return p.numpy()

def forecast(ed):
    trials,leaves=read(ed)
    for f in leaves:
        train=[r for r in trials if r['leaf']!=f and r['d']==1]
        test=[r for r in trials if r['leaf']==f]
        mem=Counter((r['a'],r['b']) for r in train)
        for r in test:
            a,b=r['a'],r['b']
            x,y=mem[a,b],mem[b,a]
            r.update(n_ab=x,n_ba=y,seen=int(x+y>0),memory=(x+1)/(x+y+2))
        for name,k in [('length',1),('form',6),('joint',10)]:
            p=fit(train,test,k)
            for r,t in zip(test,p):r[name]=t
    write(D/f'{ed}.tsv',trials)
    return trials,leaves

def summarize(ed,rows,leaves):
    idx=np.random.default_rng(35857).integers(len(leaves),size=(19999,len(leaves)))
    metrics=[];delta=[];tmp=[]
    for d in [1,3]:
        for group in ['all','known','new','new_equal']:
            sample=[r for r in rows if r['d']==d and (group=='all' or
                (group=='known' and r['seen']) or (group=='new' and not r['seen']) or
                (group=='new_equal' and not r['seen'] and len(r['a'])==len(r['b'])))]
            a=np.array([leaves.index(r['leaf']) for r in sample])
            cnt=np.bincount(a,minlength=12)
            base=dict(ed=ed,d=d,group=group,n=len(a),leaves=int((cnt>0).sum()))
            def agg(values):
                total=np.bincount(a,weights=values,minlength=12)
                return total[idx].sum(1)/cnt[idx].sum(1)
            loss={'flat':np.ones(len(a))}
            for name in ['memory','length','form','joint']:
                p=np.array([r[name] for r in sample])
                hit=np.where(np.abs(p-.5)<1e-12,.5,(p>.5).astype(float))
                lo,hi=np.quantile(agg(hit),[.025,.975])
                loss[name]=-np.log2(p)
                metrics.append(dict(**base,model=name,acc=hit.mean(),lo=lo,hi=hi,bits=loss[name].mean(),ties=int((hit==.5).sum())))
            for m in ['flat','form']:
                change=loss[m]-loss['joint']
                boots=agg(change)
                lo,hi=np.quantile(boots,[.025,.975])
                delta.append(dict(**base,ref=m,improvement=change.mean(),lo=lo,hi=hi))
                if group=='new' and m=='form':
                    tmp.append((change.mean(),boots))
    lo,hi=np.quantile(tmp[0][1]-tmp[1][1],[.025,.975])
    delta.append(dict(ed=ed,d='1-3',group='new',n='',leaves=12,ref='form',improvement=tmp[0][0]-tmp[1][0],lo=lo,hi=hi))
    return metrics,delta

def run():
    metrics=[];delta=[]
    for ed in ['ZL','IT']:
        m,s=summarize(ed,*forecast(ed))
        metrics+=m;delta+=s
        print(ed,flush=True)
    write(D/'accuracy.tsv',metrics)
    write(D/'contrasts.tsv',delta)
if __name__=='__main__':run()
