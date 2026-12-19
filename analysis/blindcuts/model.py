"""Normalised segmental language model with an exact marginal over hidden splits."""
import sys, math, csv, time, random
from collections import Counter
from pathlib import Path
import numpy as np
import torch
from torch import nn
import torch.nn.functional as F
torch.set_num_threads(1)
torch.set_num_interop_threads(1)
torch.use_deterministic_algorithms(True)
D=Path(__file__).resolve().parent
ABC='oeaydiklrtnqshcpfmg'
K=10
SEEDS=(173,521,937)
SIZES=dict(hidden=512,char=19,wide=19,large=2048,hybrid=512)
EPOCHS=20

def read(path):
    with open(path) as f:return list(csv.DictReader(f,delimiter='\t'))

def arrays(ed,group):
    r=read(D/'data'/f'{ed}_{group}.tsv')
    assert all(set(row)=={'id','text'} and len(row['text'])>=1 for row in r)
    return [row['text'] for row in r]

def vocab(seq,size):
    counts=Counter(s[i:i+k] for s in seq for k in range(2,K+1) for i in range(len(s)-k+1))
    v=list(ABC)+sorted(counts,key=lambda t:(-counts[t],t))[:size-len(ABC)]
    assert len(v)==size
    return v

def lexicon(seq,mode):
    if mode!='hybrid':return vocab(seq,SIZES[mode])
    from baselines.run import train_bpe
    rules,size=train_bpe(seq)
    units=list(ABC)+list(dict.fromkeys(''.join(p) for p in rules))
    assert len(units)==size==512
    return units

class Lattice:
    """edges[b,t,k] points to the unit spelling x[t:t+k+1], or -1."""
    def __init__(self,seq,units):
        lookup={s:i for i,s in enumerate(units)}
        self.units=units
        B,T=len(seq),max(map(len,seq))
        self.lengths=np.array(list(map(len,seq)))
        self.edges=np.full((B,T,max(map(len,units))),-1,dtype=np.int64)
        self.tokens=torch.full((B,T+1),len(ABC),dtype=torch.long)
        for b,s in enumerate(seq):
            self.tokens[b,1:len(s)+1]=torch.tensor([ABC.index(c) for c in s])
            for t in range(len(s)):
                for k in range(min(len(s)-t,self.edges.shape[-1])):
                    self.edges[b,t,k]=lookup.get(s[t:t+k+1],-1)
        self.sequence=seq

    def batches(self,seed=None,batch=64):
        rng=random.Random(seed)
        ids=list(range(len(self.lengths)))
        if seed is not None:rng.shuffle(ids)
        ids.sort(key=lambda i:self.lengths[i] if seed is None else self.lengths[i]+rng.randrange(10))
        groups=[np.array(ids[i:i+batch]) for i in range(0,len(ids),batch)]
        if seed is not None:rng.shuffle(groups)
        for ix in groups:
            n=self.lengths[ix]; T=max(n)
            yield ix,n,self.tokens[ix,:T+1],self.edges[ix,:T]

def collect(p,edges):
    return np.take_along_axis(p[:,:-1],edges,axis=2)*(edges>=0)

def fb(P,n):
    # P[b,t,k] is zero on missing edges. Scaling a unit of k letters by
    # 4**k gives the same factor on every path of the same string.
    B,T,M=P.shape
    scale=4.**np.arange(1,M+1)
    w=P*scale
    a=np.zeros((B,T+M));a[:,0]=1.
    z=np.zeros_like(a);z[np.arange(B),n]=1.
    for t in range(T):
        a[:,t+1:t+M+1]+=a[:,t,None]*w[:,t]
    for t in reversed(range(T)):
        z[:,t]+=(z[:,t+1:t+M+1]*w[:,t]).sum(1)
    total=z[:,0]
    assert np.all(np.isfinite(total)&(total>0))
    assert np.allclose(a[np.arange(B),n]/total,1,rtol=1e-8)
    post=w*(a[:,:T]/total[:,None])[:,:,None]
    for k in range(M):post[:,:,k]*=z[:,k+1:k+1+T]
    return np.log(total)-n*math.log(4),post

def em(graph):
    # Each complete line requires exactly one stop, regardless of segmentation.
    edges=graph.edges
    clean=edges>=0
    use=edges[clean]
    S=len(graph.units)
    prior=np.ones(S+1)/(S+1)
    for it in range(16):
        _,post=fb(prior[edges]*clean,graph.lengths)
        counts=np.r_[np.bincount(use,weights=post[clean],minlength=S),len(edges)]+.25
        prior=counts/counts.sum()
    return prior

class Layer(nn.Module):
    def __init__(self,w):
        super().__init__()
        self.norm=nn.LayerNorm(w); self.mid=nn.LayerNorm(w)
        self.read=nn.Linear(w,3*w)
        self.out=nn.Linear(w,w)
        self.ff=nn.Sequential(nn.Linear(w,2*w),nn.GELU(),nn.Dropout(.1),nn.Linear(2*w,w))
        self.drop=nn.Dropout(.1)
        angle=torch.arange(256.)[:,None]*1000**(-torch.arange(w//8)/(w//8))
        self.register_buffer('cos',angle.cos(),persistent=False)
        self.register_buffer('sin',angle.sin(),persistent=False)
    def rotate(self,z):
        a,b=z.chunk(2,-1)
        c,s=self.cos[:z.shape[-2]],self.sin[:z.shape[-2]]
        return torch.cat((a*c-b*s,b*c+a*s),dim=-1)
    def forward(self,x):
        b,t,w=x.shape
        q,k,v=self.read(self.norm(x)).view(b,t,3,4,w//4).permute(2,0,3,1,4).unbind()
        y=F.scaled_dot_product_attention(self.rotate(q),self.rotate(k),v,is_causal=True)
        x=x+self.drop(self.out(y.transpose(1,2).reshape(b,t,w)))
        return x+self.drop(self.ff(self.mid(x)))

class Net(nn.Module):
    def __init__(self,size,w):
        super().__init__()
        self.body=nn.Sequential(nn.Embedding(len(ABC)+1,w),Layer(w),Layer(w),nn.LayerNorm(w))
        self.pred=nn.Linear(w,size+1)
    def forward(self,x):
        return self.pred(self.body(x)).log_softmax(-1)

def objective(logp,edges,n):
    end=logp[torch.arange(len(n)),n,-1]
    if edges.shape[-1]==1:
        labels=torch.tensor(edges[:,:,0])
        score=(logp[:,:-1].gather(2,labels.clamp_min(0).unsqueeze(-1)).squeeze(-1)*(labels>=0)).sum(1)
        value=score.detach().double().numpy()
    else:
        # d log sum_path p(path) / d log p(unit | prefix) is edge posterior.
        # The posterior and marginal are computed outside the autograd graph.
        used=torch.from_numpy(edges.clip(0))
        logs=logp[:,:-1].gather(2,used)
        value,post=fb(np.exp(logs.detach().numpy().astype('d'))*(edges>=0),n)
        score=(logs*torch.from_numpy(post).float()).sum((1,2))
    return -(score+end).sum()/n.sum(),-(value+end.detach().numpy()).sum()/math.log(2)

def train(ed,mode,seeds):
    start=time.monotonic()
    seq=arrays(ed,'train')
    units=lexicon(seq,mode)
    g=Lattice(seq,units)
    init=em(g)
    width=64 if mode=='wide' else 48
    for seed in seeds:
        torch.manual_seed(seed)
        net=Net(len(units),width)
        with torch.no_grad():net.pred.bias.copy_(torch.tensor(np.log(init)))
        opt=torch.optim.AdamW(net.parameters(),lr=.004,weight_decay=.025)
        steps=len(list(g.batches()))*EPOCHS
        sched=torch.optim.lr_scheduler.CosineAnnealingLR(opt,steps,eta_min=.00025)
        curve=[]
        for epoch in range(EPOCHS):
            bits=0
            for _,n,x,edges in g.batches(seed*100+epoch):
                opt.zero_grad(set_to_none=True)
                loss,price=objective(net(x),edges,n)
                loss.backward()
                nn.utils.clip_grad_norm_(net.parameters(),1.)
                opt.step();sched.step()
                bits+=price
            curve.append(float(bits/g.lengths.sum()))
            if epoch in [0,4,9,14,19]:print(ed,mode,seed,epoch+1,round(curve[-1],4),round(time.monotonic()-start,1),flush=True)
        torch.save(dict(state=net.state_dict(),units=units,init=init.tolist(),width=width,curve=curve,seed=seed,
             params=sum(v.numel() for v in net.parameters())),D/'net'/f'{ed}_{mode}_{seed}.pt')

if __name__=='__main__':
    ed,mode=sys.argv[1:3]
    train(ed,mode,[int(v) for v in sys.argv[3:]] or (SEEDS if mode!='large' else SEEDS[:1]))
