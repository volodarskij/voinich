"""One causal layer trained on paragraph likelihoods, with matched ablations."""
import sys, time, math, json, csv
from pathlib import Path
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
D=Path(__file__).resolve().parent
OLD=D.parent/'paragraphs'
sys.path.insert(0,str(OLD))
from levels import Pack,choose,lower,pages,write,load_table,FOLDS
from infer import final_counts,evidence,infer
SEEDS=(137,431,977)
KINDS=('order','bag','last')
CASES=('ZL','IT','copy','iid')
REPS=199
EPOCHS=72

def source(ed):
    assert 'T' in FOLDS[0]
    ps=[p for p in pages(ed) if p['q']=='T']
    pack=Pack(ps,lower(ed,0))
    model=choose(ed,0)
    r=infer(pack,model)
    first=final_counts(evidence(pack,model['b']),pack,True)
    base=-final_counts(pack.orig,pack)/math.log(2)
    short=-final_counts(pack.orig,pack,True)/math.log(2)
    rows=[]
    for j,m in enumerate(pack.meta):
        rows.append(dict(**m,emit=r['e'][j].tolist(),first=first[j].tolist(),
             hmm=r['prior'][j].tolist(),base=base[j],short=short[j],
             label=int(r['post'][j].argmax()+1),
             text=[' '.join(w or '□' for w in row['words']) for row in pack.parts[j]['lines']]))
    return rows

def synth(case,real):
    rng=np.random.default_rng(216599)
    rows=[]
    for r in real:
        i=r['para']
        random_type=rng.integers(4)
        repeat=rng.random()<.9
        z=rows[-2]['truth'] if case=='copy' and i>=3 and repeat else int(random_type)
        obs=int((z+rng.choice(4,p=[.97,.01,.01,.01]))%4)
        e=np.log(np.where(np.arange(4)==obs,.97,.01)*4).tolist()
        rows.append(dict(page=r['page'],para=i,truth=z,obs=obs,emit=e,first=e,base=2,short=2))
    return rows

def prepare():
    for ed in CASES:
        rows=source(ed) if ed in CASES[:2] else synth(ed,fetch('ZL'))
        path=D/'data'/f'{ed}.json'
        path.write_text(json.dumps(rows,ensure_ascii=False,indent=1)+'\n')
        print(ed,len(rows),flush=True)

def fetch(ed):
    return json.loads((D/'data'/f'{ed}.json').read_text())

class Batch:
    def __init__(self,rows):
        self.rows=rows
        self.names=list(dict.fromkeys(r['page'] for r in rows))
        self.leaves=np.array([p[:-1] for p in self.names])
        self.folds=sorted(set(self.leaves))
        self.idx=[np.array([j for j,r in enumerate(rows) if r['page']==p]) for p in self.names]
        assert all([rows[j]['para'] for j in v]==list(range(1,1+len(v))) for v in self.idx)
        assert len(self.folds)==12 and len(self.idx)==23 and len(rows)==285
        # A query at a completed paragraph i scores i+1, in its own page only.
        E=torch.tensor([r['emit'] for r in rows],dtype=torch.float32)
        pad=lambda xs: nn.utils.rnn.pad_sequence(xs,batch_first=True)
        self.x=pad([E[v[:-1]].softmax(-1) for v in self.idx])
        self.y=pad([E[v[1:]] for v in self.idx])
        self.good=pad([torch.ones(len(v)-1,dtype=torch.bool) for v in self.idx])
    def split(self,fold):
        return np.flatnonzero(self.leaves!=fold),np.flatnonzero(self.leaves==fold)

class Attention(nn.Module):
    def __init__(self,kind):
        super().__init__()
        self.kind=kind
        self.embed=nn.Linear(4,12)
        self.qkv=nn.Linear(12,36)
        self.offset=nn.Parameter(torch.zeros(2,5))
        self.proj=nn.Linear(12,12)
        self.drop=nn.Dropout(.15)
        self.norm=nn.LayerNorm(12)
        self.ff=nn.Sequential(nn.Linear(12,24),nn.GELU(),self.drop,nn.Linear(24,12))
        self.read=nn.Sequential(nn.LayerNorm(12),nn.Linear(12,4))

    def forward(self,x):
        b,t,_=x.shape
        z=self.embed(x)
        q,k,v=self.qkv(z).reshape(b,t,3,2,6).permute(2,0,3,1,4).unbind()
        score=q@k.transpose(-1,-2)/math.sqrt(6)
        steps=torch.arange(t)
        dist=steps[:,None]-steps[None,:]
        # dist 0 is the latest completed paragraph, i.e. lag one.
        if self.kind=='order':
            score=score+3*self.offset[:,dist.clamp(0,4)]
        mask=dist==0 if self.kind=='last' else dist>=0
        w=score.masked_fill(~mask,-torch.inf).softmax(-1)
        z=self.norm(z+self.drop(self.proj((w@v).transpose(1,2).reshape(b,t,12))))
        z=z+self.drop(self.ff(z))
        return self.read(z).log_softmax(-1),w

def fit(data,train,kind,seed):
    torch.manual_seed(seed)
    net=Attention(kind)
    opt=torch.optim.AdamW(net.parameters(),lr=.012,weight_decay=.05)
    schedule=torch.optim.lr_scheduler.CosineAnnealingLR(opt,EPOCHS)
    x,y,good=data.x[train],data.y[train],data.good[train]
    for _ in range(EPOCHS):
        opt.zero_grad(set_to_none=True)
        logq,_=net(x)
        loss=-torch.logsumexp(logq+y,-1)[good].mean()
        loss.backward()
        opt.step()
        schedule.step()
    return net.eval()

def path(ed,fold):
    return D/'net'/f'{ed}_{fold}.pt'

def train(ed):
    begin=time.monotonic()
    data=Batch(fetch(ed))
    for fold in data.folds:
        train,_=data.split(fold)
        models={k:[fit(data,train,k,s).state_dict() for s in SEEDS] for k in KINDS}
        torch.save(models,path(ed,fold))
        print(ed,fold,round(time.monotonic()-begin,1),flush=True)

def restored(ed,fold):
    models={}
    for k,runs in torch.load(path(ed,fold),map_location='cpu',weights_only=True).items():
        models[k]=[]
        for state in runs:
            m=Attention(k)
            m.load_state_dict(state)
            models[k].append(m.eval())
    return models

if __name__=='__main__':
    if sys.argv[1]=='prepare':prepare()
    else:train(sys.argv[1])
