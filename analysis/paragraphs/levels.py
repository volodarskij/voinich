"""Causal hierarchical evaluator. The lower LSTM and all folds are frozen."""
from pathlib import Path
import sys, json, csv, itertools, math
from collections import defaultdict
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'reverse/neural'))
from model import encode,restore,torch,FOLDS,EOS,GAP,ABC
from corpus import pages,write
from torch import nn
import torch.nn.functional as F

SEEDS=(119,531,853)
LOG2=math.log(2)
N=EOS+1
K=4
EPOCHS=85
L2=12.
MODES=('chain','iid','plain')

def load_table(path):
    with open(path,encoding='utf-8') as f:return list(csv.DictReader(f,delimiter='\t'))

def split_page(p):
    parts=[]
    for j,line in enumerate(p['lines']):
        if j==0 or line['head'] or p['lines'][j-1]['end']:parts.append([])
        parts[-1].append(line)
    return [dict(p,lines=ls) for ls in parts]

def read_docs(ed,fold):
    if ed in ('ZL','IT'):
        ps=pages(ed)
        train=[p for p in ps if p['q'] not in FOLDS[fold]]
        test=[p for p in ps if p['q'] in FOLDS[fold]]
    else:
        assert ed in MODES and fold==0
        train,test=([json.loads(s) for s in (D/f'sim/{ed}_{part}.jsonl').read_text().splitlines()] for part in ('train','test'))
    assert len({p['id'] for p in train+test})==len(train)+len(test)
    return train,test

class Pack:
    @torch.no_grad()
    def __init__(self,ps,net):
        self.parts=[part for p in ps for part in split_page(p)]
        arrays=[encode(p) for p in self.parts]
        self.meta=[]
        self.page=[]
        self.lang=[]
        s=-1
        for j,p in enumerate(self.parts):
            if not self.page or self.parts[j-1]['id']!=p['id']:
                self.page.append([])
                self.lang.append({'A':0,'B':1,'-':2}[p['lang']])
                s+=1
            self.page[s].append(j)
            lines=p['lines']
            self.meta.append(dict(page=p['id'],q=p['q'],lang=p['lang'],para=len(self.page[s]),
                                 start=lines[0]['id'],end=lines[-1]['id'],lines=len(lines),
                                 words=sum(bool(w) for line in lines for w in line['words'])))
        self.ranges=[np.array(idx,dtype=int) for idx in self.page]
        self.lang=np.array(self.lang)
        idx=sorted(range(len(arrays)),key=lambda i:len(arrays[i]))
        probs=[None]*len(arrays)
        self.arr=[]
        # The LSTM starts afresh for each paragraph. Padding is strictly on the right.
        for start in range(0,len(idx),24):
            ii=idx[start:start+24]
            x=nn.utils.rnn.pad_sequence([arrays[k] for k in ii])
            scores=net(x[:,:,:-1])[0].double().softmax(-1)
            for i,k in enumerate(ii):
                a=arrays[k]
                probs[k]=scores[:len(a),i][a[:,0]!=GAP]
        for x in arrays:self.arr.append(x[x[:,0]!=GAP])
        self.steps=np.array(list(map(len,self.arr)))
        self.ptr=np.r_[0,self.steps.cumsum()]
        self.y=torch.cat(self.arr)[:,-1].numpy()
        self.c=torch.cat(self.arr)[:,0].numpy()
        self.p=torch.cat(probs).numpy()
        self.tally=np.stack([np.bincount(a[:,-1].numpy(),minlength=N) for a in self.arr])
        assert all(m['words']==int(r[-1]) for m,r in zip(self.meta,self.tally))
        assert np.all(self.steps>0) and np.all(self.y>=0)
        self.orig=np.log(self.p[np.arange(len(self.y)),self.y])
        self.ten=np.array([a+np.flatnonzero(self.y[a:b]==EOS)[min(9,m['words']-1)]+1
                           for m,a,b in zip(self.meta,self.ptr,self.ptr[1:])])
        self.order=[]
        for t in range(max(map(len,self.page))):
            i=np.array([i for i,p in enumerate(self.page) if t<len(p)])
            self.order.append((torch.tensor(i),torch.tensor([self.page[k][t] for k in i])))

    def inputs(self):
        return [torch.tensor(a,dtype=d) for a,d in ((self.p,torch.float64),(self.tally,torch.float64),
                               (self.ptr,torch.int64),(self.lang,torch.int64))]

def optimize(pack,k,seed,kind):
    p,counts,ptr,langs=pack.inputs()
    rng=torch.Generator().manual_seed(seed)
    bias=nn.Parameter(torch.randn(k,N,generator=rng,dtype=p.dtype)*.14)
    start=nn.Parameter(torch.zeros(3,k,dtype=p.dtype))
    shape=(k,k) if kind=='chain' else (3,k)
    step=nn.Parameter(torch.zeros(*shape,dtype=p.dtype))
    if kind=='chain':
        with torch.no_grad():step.add_(torch.eye(k)*.5)
    params=[bias,start,step]
    opt=torch.optim.Adam(params,lr=.08)
    schedule=torch.optim.lr_scheduler.CosineAnnealingLR(opt,EPOCHS,eta_min=.002)
    pre,rows=pack.order[0]
    later=torch.tensor(np.concatenate([g[1:] for g in pack.ranges]))
    groups=torch.tensor(np.concatenate([np.full(len(g)-1,lang) for g,lang in zip(pack.ranges,pack.lang)]))
    for epoch in range(EPOCHS+1):
        opt.zero_grad(set_to_none=True)
        b=bias-bias.mean(1,keepdim=True)
        # Exact relative log likelihood for all paragraphs and states.
        den=(p@b.exp().T).log().cumsum(0)
        ends=den[ptr[1:]-1]
        emit=counts@b.T-torch.diff(ends,dim=0,prepend=torch.zeros_like(ends[:1]))
        ini=start.log_softmax(1)
        trans=step.log_softmax(1)
        a=ini[langs]+emit[rows]
        if kind=='chain':
            norm=torch.logsumexp(a,1)
            value=norm.sum()
            a=a-norm[:,None]
            for t,(di,ix) in enumerate(pack.order[1:],1):
                prev=pack.order[t-1][0].numpy()
                take=np.searchsorted(prev,di.numpy())
                a=torch.logsumexp(a[take,:,None]+trans[None],dim=1)+emit[ix]
                norm=torch.logsumexp(a,1)
                value=value+norm.sum()
                a=a-norm[:,None]
        else:
            value=torch.logsumexp(a,1).sum()+torch.logsumexp(emit[later]+trans[groups],1).sum()
        # One pseudo-observation per destination, Gaussian regularization of shifts.
        obj=value-.5*L2*(b*b).sum()+ini.sum()+trans.sum()
        if epoch==EPOCHS:break
        (-obj).backward()
        opt.step()
        schedule.step()
    return dict(b=b.detach().numpy(),ini=ini.exp().detach().numpy(),T=trans.exp().detach().numpy(),
                obj=float(obj.detach()),likelihood=float(value.detach()),kind=kind,k=k,seed=seed)

def modelname(ed,fold,kind,k,seed):
    return D/'net'/f'{ed}_{fold}_{kind}{k}_{seed}.npz'

def getmodel(ed,fold,kind,k,seed):
    with np.load(modelname(ed,fold,kind,k,seed)) as x:
        return {key:v if v.ndim else v.item() for key,v in x.items()}

def choose(ed,fold,kind='chain',k=K):
    options=[getmodel(ed,fold,kind,k,seed) for seed in (SEEDS if k==K else SEEDS[:1])]
    return max(options,key=lambda m:m['obj'])

def lower(ed,fold):
    return restore(ed if ed in ['ZL','IT'] else 'ZL',fold)

def fit(ed,fold):
    import time
    start=time.monotonic()
    train,test=read_docs(ed,fold)
    pack=Pack(train,lower(ed,fold))
    cases=[(kind,k,seed) for kind,k in [('chain',4),('iid',4),('chain',2),('chain',6)]
           for seed in (SEEDS if k==K else SEEDS[:1]) if ed in ('ZL','IT') or k==4]
    for kind,k,seed in cases:
        model=optimize(pack,k,seed,kind)
        np.savez(modelname(ed,fold,kind,k,seed),**model)
        print(ed,fold,kind,k,seed,round(model['obj'],2),round(time.monotonic()-start,1),flush=True)

if __name__=='__main__':fit(sys.argv[1],int(sys.argv[2]))
