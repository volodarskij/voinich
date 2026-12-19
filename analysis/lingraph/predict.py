"""Score candidate spellings with frozen causal models, using only the preceding side."""
from corpus import *
import sys,math,time
sys.path.insert(0,str(EX))
from network import Predictor,restore,ABC,torch,np
sys.path.pop(0)
from torch.nn import functional as F
def encode(text):
    return [ABC.index(c) for c in text]

def model(ed,seed,way,mode):
    if mode=='init':
        torch.manual_seed(seed)
        return Predictor('moe').eval()
    return restore(ed,way,mode,seed)[0]

@torch.inference_mode()
def score(net,words,slots,way,bs=384):
    assert way in ('fwd','rev')
    if way=='rev':
        words=[w[::-1] for w in words]
        contexts=[s['right'][::-1] for s in slots]
    else:contexts=[s['left'] for s in slots]
    n,m=len(words),len(slots)
    ll=torch.tensor(list(map(len,contexts)))
    wl=torch.tensor(list(map(len,words)))
    lens=ll[None]+wl[:,None]
    x=torch.full((n,m,int(lens.max())+1),len(ABC),dtype=torch.long)
    for i,c in enumerate(contexts):x[:,i,1:len(c)+1]=torch.tensor(encode(c))
    for j,w in enumerate(words):x[j,torch.arange(m)[:,None],ll[:,None]+1+torch.arange(len(w))]=torch.tensor(encode(w))
    # Predict the first letter with the state immediately after reading the context.
    mask=torch.arange(x.shape[-1]-1)[None,None,:]
    check=(mask>=ll[None,:,None])&(mask<lens[:,:,None])
    assert (check.sum(2)==wl[:,None]).all()
    allp=torch.zeros((x.shape[0]*x.shape[1],2),dtype=torch.float64)
    x=x.flatten(0,1);check=check.flatten(0,1)
    for a in range(0,n*m,bs):
        t=x[a:a+bs]
        valid=check[a:a+bs]
        state=net.body(t[:,:-1])[valid]
        if net.mode=='dense':z=net.output(state+net.extra(state)).log_softmax(-1)
        else:
            g=net.router(state).log_softmax(-1)
            p=net.experts(state).reshape(-1,4,len(ABC)+1).log_softmax(-1)
            z=torch.logsumexp(g.unsqueeze(-1)+p,dim=1)
        values=z.gather(1,t[:,1:][valid].unsqueeze(1))[:,0]
        u=torch.zeros_like(valid,dtype=torch.float64)
        u[valid]=values.double()/math.log(2)
        allp[a:a+bs,0]=u.sum(1)
        allp[a:a+bs,1]=u.gather(1,valid.int().argmax(1)[:,None])[:,0]
    return allp.numpy().reshape(n,m,2)
def run(ed,seed,mode,cache):
    st=time.monotonic()
    words,slots=inputs()
    pred=[score(model(ed,seed,way,mode),words,slots,way) for way in ('fwd','rev')]
    np.save(cache/f'{ed}_{mode}_{seed}.npy',np.stack(pred))
    print(ed,seed,mode,round(time.monotonic()-st,2),flush=True)
if __name__=='__main__':run(sys.argv[1],int(sys.argv[2]),sys.argv[3],Path(sys.argv[4]))
