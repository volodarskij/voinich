"""Open-vocabulary segment model. At a renewal point, attend to all earlier letters.
Continuation and stopping inside each segment depend only on its own prefix.
"""
from infer import *
L=16
class Open(nn.Module):
    def __init__(self):
        super().__init__()
        self.initial=Net(len(ABC),48)
        self.emb=nn.Embedding(len(ABC)+1,12)
        self.local=nn.GRU(12,20,batch_first=True)
        self.next=nn.Linear(20,len(ABC)+1)
        nn.init.zeros_(self.next.bias)

    def forward(self,x,n):
        B,T=x.shape[0],x.shape[1]-1
        context=self.initial(x)
        end=context[torch.arange(B),n,-1]
        # All local states start at zero. Positions on the right are padded
        # only for vectorisation. They never enter a valid segment likelihood.
        ids=F.pad(x[:,1:],(0,L),value=len(ABC)).unfold(1,L+1,1)
        local=self.emb(ids[:,:,:L]).reshape(B*T,L,-1)
        outputs=self.local(local)[0].reshape(B,T,L,-1)
        q=self.next(outputs).log_softmax(-1)
        start=context[:,:T].gather(-1,ids[:,:,:1])
        more=q[:,:,:-1].gather(-1,ids[:,:,1:L].unsqueeze(-1)).squeeze(-1)
        prefix=torch.cat([start,more],dim=-1).cumsum(-1)
        stop=F.pad(q[:,:,:-1,-1],(0,1))
        valid=ids[:,:,:L]!=len(ABC)
        return prefix+stop,end,valid

def evaluate(net,x,n):
    logp,end,valid=net(x,n)
    likelihood,post=fb(np.exp(logp.detach().numpy().astype('d'))*valid.numpy(),n)
    surrogate=(logp*torch.tensor(post,dtype=torch.float32)).sum()+end.sum()
    price=-(likelihood+end.detach().numpy())/math.log(2)
    return -surrogate/n.sum(),price,post

def path(ed,seed):return D/f'net/{ed}_open_{seed}.pt'

def train_open(ed,seed):
    start=time.monotonic()
    g=Lattice(arrays(ed,'train'),list(ABC))
    torch.manual_seed(seed)
    net=Open()
    with torch.no_grad():net.initial.pred.bias.copy_(torch.tensor(np.log(em(g))))
    opt=torch.optim.AdamW(net.parameters(),lr=.004,weight_decay=.025)
    sched=torch.optim.lr_scheduler.CosineAnnealingLR(opt,EPOCHS*len(list(g.batches())),eta_min=.00025)
    curve=[]
    for epoch in range(EPOCHS):
        cost=0
        for ix,n,x,_ in g.batches(seed*100+epoch):
            opt.zero_grad(set_to_none=True)
            loss,bits,_=evaluate(net,x,n)
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(),1.)
            opt.step();sched.step()
            cost+=bits.sum()
        curve.append(float(cost/g.lengths.sum()))
        if epoch in [0,4,9,14,19]:print(ed,seed,epoch+1,round(curve[-1],5),round(time.monotonic()-start,1),flush=True)
    torch.save(dict(state=net.state_dict(),seed=seed,params=sum(v.numel() for v in net.parameters()),curve=curve),path(ed,seed))

@torch.no_grad()
def infer_open(ed):
    seq=arrays(ed,'test');g=Lattice(seq,list(ABC))
    ids=[r['id'] for r in read(D/f'data/{ed}_test.tsv')]
    stats=[];all_q=[];all_b=[]
    for seed in SEEDS:
        state=torch.load(path(ed,seed),weights_only=True,map_location='cpu')
        net=Open();net.load_state_dict(state['state']);net.eval()
        qq=[None]*len(seq)
        b=np.zeros(len(seq))
        for ix,n,x,_ in g.batches(batch=48):
            _,cost,post=evaluate(net,x,n)
            b[ix]=cost
            for j,i in enumerate(ix):qq[i]=post[j,1:n[j]].sum(1).clip(0,1)
        all_q.append(qq);all_b.append(b)
        stats.append(dict(seed=seed,params=state['params'],curve=serialize(state['curve']),bpc=b.sum()/g.lengths.sum()))
    rows=[]
    for i,k in enumerate(ids):
        mean=np.mean([a[i] for a in all_q],axis=0)
        rows.append(dict(id=k,prob=serialize(mean),mask=mask(mean),bits=np.mean([a[i] for a in all_b]),
                   **{f'bits{s}':a[i] for s,a in zip(SEEDS,all_b)},
                   **{f'mask{s}':mask(a[i]) for s,a in zip(SEEDS,all_q)}))
    write(D/f'out/{ed}_open.tsv',rows)
    write(D/f'out/{ed}_open_runs.tsv',stats)
if __name__=='__main__':
    if len(sys.argv)==3:train_open(sys.argv[1],int(sys.argv[2]))
    else:infer_open(sys.argv[1])
