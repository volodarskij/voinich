"""Fixed five-fold, leave-pages-out message-passing objective. No test input."""
from common import *
import torch,math,sys,time
from torch import nn
from torch.nn import functional as F
torch.set_num_threads(1)
torch.set_num_interop_threads(1)
torch.use_deterministic_algorithms(True)
WIDTH=32
def tensor(a):return torch.as_tensor(a,dtype=torch.float32)
def normalized(a):
    x=a.astype(float,copy=True)
    ix=np.flatnonzero(x.sum(axis=1)==0)
    x[ix,ix]=1
    return x/x.sum(1)[:,None]
def graph(a,s,mode):
    assert mode in VARIANTS
    eye=np.eye(len(a))
    return tensor(np.stack([eye,normalized(s) if mode in ('sim','full','permuted') else eye,
          normalized(a.T) if mode in ('seq','full','permuted') else eye,
          normalized(a) if mode in ('seq','full','permuted') else eye]))
def prior(a):
    p=a.sum(axis=0)+.5
    return tensor(np.log(p/p.sum()))

class Network(nn.Module):
    def __init__(self,width):
        super().__init__()
        self.project=nn.Sequential(nn.Linear(width,WIDTH),nn.LayerNorm(WIDTH),nn.GELU())
        self.layers=nn.ModuleList([nn.Sequential(nn.Linear(4*WIDTH,WIDTH),nn.GELU(),nn.Dropout(.15)) for _ in range(2)])
        self.norm=nn.ModuleList([nn.LayerNorm(WIDTH) for _ in range(2)])
        self.left=nn.Linear(WIDTH,16)
        self.right=nn.Linear(WIDTH,16,bias=False)
    def forward(self,x,adj,lp):
        h=self.project(x)
        for f,n in zip(self.layers,self.norm):
            messages=(adj@h).transpose(0,1).reshape(h.shape[0],4*WIDTH)
            h=n(h+f(messages))
        logits=self.left(h)@self.right(h).T/4+lp[None]
        return logits.log_softmax(1),h
def fit(seed,mode,parts,x,sim):
    torch.manual_seed(seed)
    net=Network(x.shape[1])
    opt=torch.optim.AdamW(net.parameters(),lr=.005,weight_decay=.03)
    sched=torch.optim.lr_scheduler.CosineAnnealingLR(opt,T_max=100,eta_min=.0004)
    whole=parts.sum(0)
    if mode=='permuted':
        perm=np.random.default_rng(seed+301).permutation(len(sim))
        sim=sim[np.ix_(perm,perm)]
    folds_in=[(graph(whole-target,sim,mode),prior(whole-target),tensor(target/target.sum())) for target in parts]
    order=np.random.default_rng(1321)
    losses=[]
    for epoch in range(20):
        cost=[]
        for j in order.permutation(5):
            args,prior_j,target=folds_in[j]
            opt.zero_grad(set_to_none=True)
            p,_=net(x,args,prior_j)
            loss=-(p*target).sum()
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(),1.)
            opt.step()
            sched.step()
            cost.append(float(loss.detach())/math.log(2))
        losses.append(np.mean(cost))
    net.eval()
    with torch.no_grad():
        p,h=net(x,graph(whole,sim,mode),prior(whole))
    return net,p.double().exp().numpy(),h.numpy(),losses

def run(ed):
    start=time.monotonic()
    OUT.mkdir(exist_ok=True)
    (D/'net').mkdir(exist_ok=True)
    parts,assignment=folds(ed)
    x=tensor(features())
    sim=edges()
    ans=dict(words=np.array(words()),train=parts.sum(0),folds=parts)
    write(OUT/f'folds_{ed}.tsv',[dict(leaf=k,fold=j) for k,j in sorted(assignment.items())])
    for mode in VARIANTS:
        bank=[]
        for seed in SEEDS:
            net,p,h,losses=fit(seed,mode,parts,x,sim)
            torch.save(net.state_dict(),D/f'net/{ed}_{mode}_{seed}.pt')
            bank.append((p,h,losses))
        ans[mode]=np.stack([a[0] for a in bank])
        ans[mode+'_loss']=np.stack([a[2] for a in bank])
        if mode=='full':ans['embedding']=np.stack([a[1] for a in bank])
        print(ed,mode,round(np.mean(ans[mode+'_loss'][:,-1]),5),round(time.monotonic()-start,2),flush=True)
    np.savez_compressed(OUT/f'{ed}.npz',**ans)
if __name__=='__main__':run(sys.argv[1])
