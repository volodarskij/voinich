"""Episodic prototype classifier. Gating network mixes distances of specialists."""
import json
import numpy as np
import torch
from torch import nn
import torch.nn.functional as F
from make import CLASSES,HERE

torch.set_num_threads(1)
torch.use_deterministic_algorithms(True)
SEEDS=(33061,33062,33063)


def load(split):
    d=np.load(HERE/f'data{split}.npz')
    meta=json.loads(str(d['meta']))
    return torch.from_numpy(d['x']),torch.tensor([a[2] for a in meta]),d['dims'].tolist(),meta


class Prototypes(nn.Module):
    def __init__(self,widths):
        super().__init__()
        self.widths=widths
        self.experts=nn.ModuleList([
            nn.Sequential(nn.Linear(n,48),nn.SiLU(),nn.Dropout(.1),nn.Linear(48,24))
            for n in widths])
        self.weights=nn.Sequential(nn.Linear(sum(widths),24),nn.SiLU(),nn.Linear(24,len(widths)))

    def embed(self,x):
        return torch.stack([f(u) for f,u in zip(self.experts,x.split(self.widths,dim=-1))],dim=-2)

    def forward(self,support,query):
        # One prototype per support class and specialist. Class ordering is interchangeable.
        ref=self.embed(support).mean(1)
        dist=(self.embed(query)[:,None]-ref[None,:]).square().mean(-1)
        gate=.9*self.weights(query).softmax(-1)+.1/len(self.widths)
        return -torch.sum(dist*gate[:,None,:],dim=-1)


def fit(x,y,dims,seed):
    torch.manual_seed(seed)
    net=Prototypes(dims)
    opt=torch.optim.AdamW(net.parameters(),lr=.004)
    # Row order of make.py: [draw1, five mechanisms], [draw2, five mechanisms], ...
    # Sampling without replacement prevents support/query identity.
    by_key=x.view(-1,5,x.size(-1)).transpose(0,1).contiguous()
    assert torch.equal(y.view(-1,5),torch.arange(5).expand(len(y)//5,5))
    target=torch.arange(5).repeat_interleave(12)
    for step in range(600):
        # Support and queries use distinct source languages in 1/2 of episodes.
        if step%2==0:
            s,t=torch.randperm(4)[:2]
            si=torch.randperm(by_key.size(1)//4)[:8]*4+s
            qi=torch.randperm(by_key.size(1)//4)[:12]*4+t
        else:
            ix=torch.randperm(by_key.size(1))[:20]
            si,qi=ix[:8],ix[8:]
        scores=net(by_key[:,si],by_key[:,qi].reshape(60,-1))
        loss=F.cross_entropy(scores,target,label_smoothing=.025)
        opt.zero_grad()
        loss.backward()
        opt.step()
    return net.eval()


def ridge(x,y):
    # L2-regularized multinomial logistic regression.
    w=torch.zeros(x.shape[1],5,requires_grad=True)
    b=torch.zeros(5,requires_grad=True)
    opt=torch.optim.LBFGS([w,b],max_iter=120,line_search_fn='strong_wolfe')
    def closure():
        opt.zero_grad()
        loss=F.cross_entropy(x@w+b,y)+.003*w.square().sum()
        loss.backward()
        return loss
    opt.step(closure)
    return w.detach(),b.detach()


def distance(x,y,query):
    return torch.stack([torch.cdist(query,x[y==i]).topk(5,largest=False).values.mean(1)
                        for i in range(5)],1)


def train():
    x,y,dims,_=load(0)
    mean=x.mean(0)
    sigma=x.std(0).clamp(min=1e-6)
    z=(x-mean)/sigma
    a,ay,_,_=load(1)
    cal={}
    models={}
    for name,d in [('main',dims),('no_space',dims[:2])]:
        dist=distance(z[:,:sum(d)],y,((a-mean)/sigma)[:,:sum(d)])
        cal[name]=torch.stack([dist[ay==j,j] for j in range(5)])
        models[name]=[fit(z[:,:sum(d)].clamp(-5,5),y,d,s).state_dict() for s in SEEDS]
    models['linear']=ridge(z.clamp(-5,5),y)
    torch.save(dict(models=models,x=z,y=y,dims=dims,mean=mean,sigma=sigma,cal=cal),HERE/'weights.pt')


@torch.no_grad()
def infer(data):
    state=torch.load(HERE/'weights.pt',map_location='cpu',weights_only=True)
    z=(torch.as_tensor(data)-state['mean'])/state['sigma']
    x,y=state['x'],state['y']
    results={}
    for name,models in state['models'].items():
        key='main' if name=='linear' else name
        n=sum(state['dims'] if key=='main' else state['dims'][:2])
        dist=distance(x[:,:n],y,z[:,:n])
        cal=state['cal'][key]
        pval=(1+(cal[None,:,:]>=dist[:,:,None]).sum(2))/(cal.shape[1]+1)
        if name=='linear':
            w,b=models
            probs=(z.clamp(-5,5)@w+b).softmax(-1)
        else:
            d=state['dims'] if name=='main' else state['dims'][:2]
            net=Prototypes(d).eval()
            s=torch.stack([x[y==j,:sum(d)] for j in range(5)]).clamp(-5,5)
            q=z[:,:sum(d)].clamp(-5,5)
            preds=[]
            for record in models:
                net.load_state_dict(record)
                preds.append(net(s,q).softmax(-1))
            probs=torch.stack(preds).mean(0)
        probs=(.99*probs.double()+.01/5)
        probs=probs/probs.sum(1,keepdims=True)
        peak,ix=probs.max(1)
        p=pval.gather(1,ix[:,None])[:,0]
        results[name]=[dict(zip(CLASSES,row.tolist()),reject=int(a<.6 or b<=.05),pdist=float(b))
                       for row,a,b in zip(probs,peak,p)]
    return results

if __name__=='__main__':
    train()
