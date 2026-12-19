"""Soft output mixture or a single output with a size-matched residual MLP."""
import sys,math,time,csv
from pathlib import Path
import numpy as np
from torch import nn
import torch
from torch.nn import functional as F
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'blindcuts'))
from model import Layer, Net, Lattice, em, ABC, SEEDS, EPOCHS, read
sys.path.pop(0)
D=HERE
C=len(ABC)+1
W=48
E=4

def dataset(ed,part,direction):
    base=D/('roles' if ed=='toy' else 'data')
    records=read(base/f'{ed}_{part}.tsv')
    assert all(set(r)=={'id','text'} and len(r['text'])>=2 for r in records)
    texts=[r['text'] for r in records]
    if direction=='rev':texts=[s[::-1] for s in texts]
    else:assert direction=='fwd'
    return Lattice(texts,list(ABC))

class Predictor(nn.Module):
    def __init__(self,mode):
        super().__init__()
        self.mode=mode
        self.body=nn.Sequential(nn.Embedding(C,W),Layer(W),Layer(W),nn.LayerNorm(W))
        if mode in ('moe','fixed'):
            self.router=nn.Linear(W,E)
            self.experts=nn.Linear(W,E*C)
            if mode=='fixed':self.router.requires_grad_(False)
        else:
            assert mode=='dense'
            self.extra=nn.Sequential(nn.Linear(W,32),nn.GELU(),nn.Linear(32,W))
            self.output=nn.Linear(W,C)

    def forward(self,x):
        z=self.body(x)
        if self.mode=='dense':return self.output(z+self.extra(z)).log_softmax(-1),None,None
        logg=self.router(z).log_softmax(-1) if self.mode=='moe' else z.new_full((*z.shape[:2],E),-math.log(E))
        experts=self.experts(z).view(*z.shape[:2],E,C).log_softmax(-1)
        return torch.logsumexp(logg.unsqueeze(-1)+experts,dim=2),logg.exp(),experts

def path(ed,direction,mode,seed):return D/f'net/{ed}_{direction}_{mode}_{seed}.pt'

def train(ed,direction,mode,seed):
    start=time.monotonic()
    graph=dataset(ed,'train',direction)
    initial=torch.tensor(np.log(em(graph)),dtype=torch.float32)
    torch.manual_seed(seed)
    net=Predictor(mode)
    with torch.no_grad():
        if mode in ('moe','fixed'):net.experts.bias.copy_(initial.repeat(E))
        else:net.output.bias.copy_(initial)
    opt=torch.optim.AdamW(net.parameters(),lr=.004,weight_decay=.025)
    sched=torch.optim.lr_scheduler.CosineAnnealingLR(opt,EPOCHS*len(list(graph.batches())),eta_min=.00025)
    curve=[]
    for epoch in range(EPOCHS):
        bits=0.
        for ix,n,x,edges in graph.batches(seed*100+epoch):
            opt.zero_grad(set_to_none=True)
            logp,gate,_=net(x)
            targets=F.pad(x[:,1:],(0,1),value=C-1)
            use=torch.arange(x.shape[1])[None]<=torch.from_numpy(n)[:,None]
            loss=-logp.gather(2,targets[:,:,None])[:,:,0][use].sum()
            bits+=loss.item()/math.log(2)
            objective=loss/n.sum()
            if gate is not None:objective=objective+.04*(gate[use].mean(0)-.25).square().sum()
            objective.backward()
            nn.utils.clip_grad_norm_(net.parameters(),1.)
            opt.step();sched.step()
        curve.append(float(bits/graph.lengths.sum()))
        if epoch in [0,4,9,14,19]:print(ed,direction,mode,seed,epoch+1,round(curve[-1],5),round(time.monotonic()-start,1),flush=True)
    torch.save(dict(state=net.state_dict(),seed=seed,params=sum(v.numel() for v in net.parameters() if v.requires_grad),curve=curve),
               path(ed,direction,mode,seed))

def restore(ed,direction,mode,seed):
    pkg=torch.load(path(ed,direction,mode,seed),map_location='cpu',weights_only=True)
    net=Predictor(mode)
    net.load_state_dict(pkg.pop('state'))
    return net.eval(),pkg

if __name__=='__main__':
    train(*sys.argv[1:4],int(sys.argv[4]))
