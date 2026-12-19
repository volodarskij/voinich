"""Blind page-level generator probe. Use train, internal and external commands."""
import argparse, collections, hashlib, json, math, csv, sys
from pathlib import Path
import numpy as np
import torch
from torch import nn

torch.set_num_threads(1)
torch.set_num_interop_threads(1)
SOURCE=Path('../public/train.jsonl')
DATA_HASH='ad29288d91c7633ff6b9c8f6c0b77d489ccb1d3880b7446fbacfe081b51808ab'
ART=Path('models')
FEATURES=['style','column','row','paragraph']
MODELS=['word']+['no_'+f for f in FEATURES]+['line','block']
PAIRS=[('no_'+f,'word') for f in FEATURES]+[('word','line'),('line','block')]
SEEDS=[179,816]
# End of word also serves as start marker on input.
ALPHA='.'+'acdefghiklmnopqrsty'+'?'
N=len(ALPHA)
assert len(set(ALPHA))==N
SIZES=[N,2,10,5,6]
OFFSET=np.cumsum([0]+SIZES[:-1])
VOC={x:i for i,x in enumerate(ALPHA)}

def load(path):
    docs=[json.loads(l) for l in path.read_text().splitlines() if l.strip()]
    assert len(docs)==len({p['id'] for p in docs}) and docs
    for p in docs:
        assert p['lang'] in ['A','B'] and len(p['lines'])==30
        assert all(len(row)==10 and all(isinstance(w,str) and w and '.' not in w for w in row) for row in p['lines'])
    return docs

def split():
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==DATA_HASH
    pages=load(SOURCE)
    train,held=[],[]
    for lang in 'AB':
        pp=sorted([p for p in pages if p['lang']==lang],key=lambda x:hashlib.sha256(('structure-v1/'+x['id']).encode()).digest())
        train+=pp[:36]
        held+=pp[36:]
    return train, held

def words(pages):
    return [[w for row in p['lines'] for w in row] for p in pages]

def encode(pages,kind):
    span={'line':10,'block':50}.get(kind,1)
    xs=[]
    for n,(p,ww) in enumerate(zip(pages,words(pages))):
        for j,w in enumerate(ww):
            if j%span==0:
                xs.append([])
            f=[int(p['lang']=='B'),j%10,j//10%5,j//50]
            if kind.startswith('no_'):
                f[FEATURES.index(kind[3:])]=0
            ids=[0]+[VOC.get(c,N-1) for c in w]+[0]
            xs[-1].extend([[a,*f,b,300*n+j+1] for a,b in zip(ids,ids[1:])])
    xs.sort(key=len)
    arr=np.zeros((len(xs),len(xs[-1]),7),dtype=np.int64)
    lens=[]
    for i,xx in enumerate(xs):
        lens.append(len(xx))
        arr[i,:len(xx)]=xx
    arr[:,:,:5]+=OFFSET
    return torch.from_numpy(arr),torch.tensor(lens)

class Net(nn.Module):
    def __init__(self):
        super().__init__()
        self.emb=nn.Embedding(sum(SIZES),16)
        self.rnn=nn.LSTM(80,56,batch_first=True)
        self.out=nn.Linear(56,N)
    def forward(self,x):
        z=self.emb(x[:,:,:5]).flatten(2)
        h,_=self.rnn(z)
        return self.out(h)

def minibatches(dataset,kind,training):
    x,lens=dataset
    size={'line':64,'block':14}.get(kind,640)
    # Mix lengths during training. Sort chunks to reduce padding.
    if training:
        order=torch.randperm(len(x))
        groups=[]
        for a in order.split(4*size):
            groups.extend(a.sort().values.split(size))
        batches=[groups[i] for i in torch.randperm(len(groups)).tolist()]
    else:
        batches=torch.arange(len(x)).split(size)
    for a in batches:
        z=x[a,:int(lens[a[-1]])]
        yield z, z[:,:,6].ne(0)

def fit(kind,seed,ds):
    torch.manual_seed(seed)
    net=Net()
    optim=torch.optim.AdamW(net.parameters(),lr=.009)
    for epoch in range(16):
        if epoch in [9,13,15]:
            optim.param_groups[0]['lr']*=.4
        acc=cnt=0
        for x,mask in minibatches(ds,kind,True):
            optim.zero_grad(set_to_none=True)
            loss=nn.functional.cross_entropy(net(x)[mask],x[:,:,5][mask])
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(),1.)
            optim.step()
            acc+=float(loss.detach())*int(mask.sum())
            cnt+=int(mask.sum())
    print(kind,seed,round(acc/math.log(2)/len_train_words,4),flush=True)
    torch.save(net.state_dict(),ART/f'{kind}-{seed}.pt')

@torch.no_grad()
def score(pages,kind):
    ds=encode(pages,kind)
    nets=[]
    for seed in SEEDS:
        net=Net()
        net.load_state_dict(torch.load(ART/f'{kind}-{seed}.pt',map_location='cpu',weights_only=True))
        nets.append(net.eval())
    res=torch.zeros(len(pages)*300,dtype=torch.float64)
    for x,mask in minibatches(ds,kind,False):
        probs=sum(net(x)[mask].softmax(-1) for net in nets)/len(nets)
        nll=-probs.gather(1,x[:,:,5][mask][:,None]).squeeze(1).double().log2()
        res.scatter_add_(0,x[:,:,6][mask]-1,nll)
    return res.numpy().reshape(-1,300)

if __name__=='__main__' and sys.argv[1:] == ['train']:
    ART.mkdir(exist_ok=True)
    train,_=split()
    len_train_words=len(train)*300
    for kind in MODELS:
        ds=encode(train,kind)
        for seed in SEEDS:
            fit(kind,seed,ds)
