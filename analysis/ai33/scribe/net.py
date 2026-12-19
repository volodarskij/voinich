"""Small conditional models for the same two restoration tasks. No target tokens as input."""
import sys, time, itertools, argparse
import torch
from torch import nn
from torch.nn import functional as F
import numpy as np
from prepare import K, NBACK, HERE
torch.set_num_threads(1)
torch.use_deterministic_algorithms(True)
SEEDS=[33,79]
BATCH=768
EPOCHS=12
CONFIGS=[''.join(v) or 'base' for i in range(5) for v in itertools.combinations('SPAM',i)]
CONTROL=['Sshift','Sordinal','Sabove','Pexact','Pedit','Spos','basepos']
def data(edition):
    a=np.load(HERE/edition/'input.npz')
    t={k:torch.from_numpy(v).long() if v.dtype==np.int16 else torch.from_numpy(v) for k,v in a.items()}
    t['valid']=t['valid'].bool()
    t['form']=F.one_hot(t['x'],K).flatten(1).float()
    # Sources for exact or one-edit copies, separately, both strictly earlier.
    m=t['mem'][:,:,1]
    t['ptype']=torch.stack([(m==1)|(m==3),(m==2)|(m==4)],1)
    t['features']=torch.stack([(m>2).float(),torch.linspace(0,1,NBACK).expand_as(m)],2)
    t['sources']=F.one_hot(t['mem'][:,:,0],7)[:,:,1:].float()
    t['heads']=F.one_hot(t['sp'],7)[:,:,:,1:].float()
    return t

class Writer(nn.Module):
    def __init__(self,mode,d):
        super().__init__()
        self.mode=mode
        self.spatial='S' in mode
        self.copy='P' in mode
        self.ae='A' in mode
        self.multi='M' in mode
        self.zdim=d['z'].shape[1]
        self.enc=nn.Sequential(nn.Linear(9*K,32),nn.Tanh())
        self.context=nn.Linear(d['c'].shape[1],20)
        self.style=nn.Linear(self.zdim,16)
        # The two subnets first meet here. No teacher forcing of labels between tasks.
        self.mix=nn.Sequential(nn.Linear(68+12,40),nn.Tanh(),nn.Dropout(.13))
        self.output=nn.Linear(40,18 if self.multi else 6)
        if self.multi:self.router=nn.Linear(16,3)
        if self.ae:
            self.bottle=nn.Sequential(nn.Linear(32,12),nn.Tanh())
            self.recover=nn.Linear(12,32)
            self.decoder=nn.Sequential(nn.Linear(28,48),nn.Tanh(),nn.Linear(48,9*K+6))
        if self.spatial:
            self.look=nn.Linear(68,6)
            self.register_buffer('bias',torch.tensor([[0.,2.,0.],[0.,2.,0.]]))
        if self.copy:
            self.memgate=nn.Linear(40,3)
            self.memkey=nn.Linear(40,4)
            self.register_buffer('prior',torch.tensor([0.,-2.,-2.]))
    def forward(self,d,j,intervene=False):
        z=d['z'][j]
        if intervene:z[:,4]=1-z[:,4]
        style=self.style(z).tanh()
        form=self.enc(d['form'][j])
        valid=d['valid'][j]
        anc=0.
        if self.ae:
            code=self.bottle(form)
            form=self.recover(code).tanh()
            if self.training:
                r=self.decoder(torch.cat([code,style],1))
                anc=.4*F.cross_entropy(r[:,:-6].reshape(-1,K),d['x'][j].reshape(-1))
                anc=anc+.2*F.cross_entropy(r[:,-6:].masked_fill(~valid,-1e5),d['y'][j])
        h=torch.cat([form,self.context(d['c'][j]).tanh(),style],1)
        if self.spatial:
            v=d['heads'][j]
            if self.mode=='Sshift': v=v[:,[2,1]]
            else:v=v[:,:2]
            if self.mode=='Sordinal':v[:,0]=0
            elif self.mode=='Sabove':v[:,1]=0
            att=(self.look(h).reshape(-1,2,3)+self.bias).softmax(-1)
            space=(att.unsqueeze(-1)*v).sum(2).flatten(1)
        else:space=h.new_zeros((len(j),12))
        a=self.mix(torch.cat([h,space],1))
        logits=self.output(a).reshape(len(j),-1,6).masked_fill(~valid[:,None,:],-1e5)
        route=self.router(style).softmax(1) if self.multi else h.new_ones((len(j),1))
        p=(route[:,:,None]*logits.softmax(-1)).sum(1)
        gate=h.new_zeros((len(j),3))
        if self.copy:
            can=d['ptype'][j]
            if self.mode=='Pexact':can[:,1]=False
            if self.mode=='Pedit':can[:,0]=False
            sim=torch.bmm(self.memkey(a).reshape(-1,2,2),d['features'][j].transpose(1,2))
            weights=sim.masked_fill(~can,-1e5).softmax(2)
            ballots=torch.bmm(weights,d['sources'][j])
            allowed=torch.cat([torch.ones_like(can[:,:1,0]),can.any(2)],1)
            gate=(self.memgate(a)+self.prior).masked_fill(~allowed,-1e5).softmax(1)
            p=gate[:,:1]*p+(gate[:,1:,None]*ballots).sum(1)
        return p,anc,route,gate

def fit(mode,d,fold,seed):
    torch.manual_seed(seed)
    tr=torch.where(d['f']!=fold)[0]
    te=torch.where(d['f']==fold)[0]
    net=Writer(mode,d)
    optimizer=torch.optim.AdamW(net.parameters(),lr=.006,weight_decay=.025)
    schedule=torch.optim.lr_scheduler.CosineAnnealingLR(optimizer,EPOCHS,eta_min=.0005)
    gen=torch.Generator().manual_seed(seed+7)
    for epoch in range(EPOCHS):
        for j in tr[torch.randperm(len(tr),generator=gen)].split(BATCH):
            p,anc,_,_=net(d,j)
            loss=F.nll_loss(p.clamp_min(1e-8).log(),d['y'][j])+anc
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            optimizer.step()
        schedule.step()
    net.eval()
    with torch.inference_mode():
        p,_,r,g=net(d,te)
        alt=net(d,te,True)[0] if mode in ('A','SPAM','base') else p
        assert torch.isfinite(p).all() and (p[~d['valid'][te]]==0).all()
        assert torch.allclose(p.sum(1),torch.ones(len(te)),atol=2e-6)
        return te,torch.cat([p,alt,r,g],1).numpy()

def run(d,mode,edition):
    start=time.time()
    if mode.endswith('pos'):
        assert edition=='ZL'
        d=d.copy()
        source=d['sp'][:,0,1]
        # Fixed intervention on outcomes, preserving all originally observed histories.
        select=(torch.rand(len(source),generator=torch.Generator().manual_seed(330))<.8)&(source>0)
        d['y']=torch.where(select,source-1,d['y'])
    arrays=[]
    for seed in SEEDS:
        result=None
        for fold in range(4):
            te,v=fit(mode,d,fold,seed)
            if result is None:result=np.full((len(d['y']),v.shape[1]),np.nan,np.float32)
            result[te.numpy()]=v
        assert np.isfinite(result).all()
        arrays.append(result)
    np.savez_compressed(HERE/edition/(mode+'.npz'),v=arrays,y=d['y'].numpy())
    print(edition,mode,round(time.time()-start,1),'s',flush=True)
if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('edition',choices=['ZL','IT'])
    args.add_argument('--split',type=int,default=1)
    args.add_argument('--index',type=int,default=0)
    par=args.parse_args()
    modes=CONFIGS+(CONTROL if par.edition=='ZL' else [])
    dataset=data(par.edition)
    for mode in modes[par.index::par.split]:run(dataset,mode,par.edition)
