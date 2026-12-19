"""Small common local path plus five interchangeable history channels."""
import torch,math
from torch import nn
from torch.nn import functional as F
from inputs import K
torch.set_num_threads(1)
torch.use_deterministic_algorithms(True)

class Selective(nn.Module):
    """Single compact Mamba-1 block. Causal depthwise filter + input-dependent delta, B, C."""
    def __init__(self,width=12,n=4):
        super().__init__()
        self.n=n
        self.proj=nn.Linear(6,2*width,bias=False)
        self.conv=nn.Conv1d(width,width,4,groups=width,padding=3)
        self.dynamic=nn.Linear(width,2*n+2,bias=False)
        self.dt=nn.Linear(2,width)
        self.log_rate=nn.Parameter(torch.arange(1.,n+1).log().repeat(width,1))
        self.skip=nn.Parameter(torch.ones(width))
        self.out=nn.Linear(width,width,bias=False)
        with torch.no_grad():
            times=torch.linspace(math.log(.003),math.log(.12),width).exp()
            self.dt.bias.copy_(torch.expm1(times).log())
    @staticmethod
    def scan(a,b):
        # a = log(decay), b = additive input. Break prefix sums into stable ranges.
        size=32
        h=torch.zeros_like(b[:,0])
        parts=[]
        for aa,bb in zip(a.split(size,1),b.split(size,1)):
            pref=aa.cumsum(1)
            states=pref.exp()*(h[:,None]+(bb*(-pref).exp()).cumsum(1))
            parts.append(states)
            h=states[:,-1]
        return torch.cat(parts,1)
    def forward(self,v):
        u,z=self.proj(v).chunk(2,-1)
        u=F.silu(self.conv(u.transpose(1,2))[:,:,:u.size(1)].transpose(1,2))
        dt,b,c=self.dynamic(u).split([2,self.n,self.n],-1)
        delta=F.softplus(self.dt(dt)).clamp(max=.25)
        a=-delta.unsqueeze(-1)*self.log_rate.exp().clamp(max=5)
        update=(u*delta).unsqueeze(-1)*b.unsqueeze(-2)
        h=self.scan(a,update)
        y=(h*c.unsqueeze(-2)).sum(-1)+self.skip*u
        return self.out(y*F.silu(z))

class Reader(nn.Module):
    def __init__(self,mode,d):
        super().__init__()
        self.mode=mode
        self.char=nn.Linear(9*K,32)
        self.near=nn.Linear(d['ctx'].shape[1],20)
        self.place=nn.Linear(d['style'].shape[1],16)
        self.judge=nn.Sequential(nn.Linear(80,40),nn.Tanh(),nn.Dropout(.13),nn.Linear(40,6))
        if mode=='rnn': self.mem=nn.RNN(6,12,batch_first=True)
        if mode=='lstm':
            self.mem=nn.LSTM(6,12,batch_first=True)
            with torch.no_grad():
                self.mem.bias_ih_l0[12:24]=torch.linspace(.5,3.8,12)
                self.mem.bias_hh_l0[12:24]=0.
        if mode=='mamba': self.mem=Selective()
        if mode=='count': self.mem=nn.Linear(8,12)
    def history(self,events):
        if self.mode in ('rnn','lstm'):
            r=self.mem(events)[0]
        elif self.mode=='mamba':
            r=self.mem(events)
        elif self.mode=='count':
            totals=events.cumsum(1)
            n=totals.sum(-1,keepdim=True)
            f=totals/n.clamp_min(1.)
            r=self.mem(torch.cat([f,torch.log1p(n)/5,n/(8+n)],-1)).tanh()
        else:
            return events.new_zeros((*events.shape[:2],12))
        # Consume an observation only AFTER predicting it.
        return F.pad(r[:,:-1],(0,0,1,0))
    def forward(self,d,index,good):
        i=index[good]
        state=self.history(d['events'][index])[good]
        h=torch.cat([self.char(d['form'][i]).tanh(),self.near(d['ctx'][i]).tanh(),
                     self.place(d['style'][i]).tanh(),state],1)
        return self.judge(h).masked_fill(~d['valid'][i],-1e4)

def tensors(raw):
    t={k:torch.from_numpy(raw[k]) for k in ['style','ctx','y']}
    t['form']=F.one_hot(torch.from_numpy(raw['x']).long(),K).flatten(1).float()
    t['events']=F.one_hot(t['y'],6).float()
    t['valid']=(torch.arange(6)[None,:]<2)==(torch.from_numpy(raw['task'])[:,None]==0)
    return t
