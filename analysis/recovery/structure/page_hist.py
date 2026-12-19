"""Predict the last half of each page from the character histogram of the first."""
from model import *

class Profile(Net):
    def __init__(self):
        super().__init__()
        self.adjust=nn.Linear(N,80,bias=False)
    def forward(self,x,h):
        z=self.emb(x[:,:,:5]).flatten(2)
        k=(x[:,0,6]-1)//150
        z=z+self.adjust(h[k])[:,None,:]
        state,_=self.rnn(z)
        return self.out(state)

def profile(pages):
    vectors=[]
    for row in words(pages):
        # For training: pair each half with the opposite half. Only score the last half.
        for half in [row[150:],row[:150]]:
            counter=collections.Counter(''.join(half))
            vectors.append([counter[c]/150 for c in ALPHA])
    return torch.tensor(vectors,dtype=torch.float)

def standardized(train,pages):
    ref=profile(train)
    return (profile(pages)-ref.mean(0))/ref.std(0).clamp_min(.025)

def train_profile(train):
    ds=encode(train,'word')
    hist=standardized(train,train)
    for seed in SEEDS:
        torch.manual_seed(seed)
        m=Profile()
        opt=torch.optim.AdamW(m.parameters(),lr=.009)
        for epoch in range(16):
            if epoch in (9,13,15):
                opt.param_groups[0]['lr']*=.4
            for x,mask in minibatches(ds,'word',True):
                opt.zero_grad(set_to_none=True)
                loss=nn.functional.cross_entropy(m(x,hist)[mask],x[:,:,5][mask])
                loss.backward()
                nn.utils.clip_grad_norm_(m.parameters(),1.)
                opt.step()
        print('profile',seed,flush=True)
        torch.save(m.state_dict(),ART/f'profile-{seed}.pt')

@torch.no_grad()
def profile_score(train,pages):
    ds=encode(pages,'word')
    hist=standardized(train,pages)
    hist[::2]=0  # remove second-half histograms completely
    nets=[]
    for seed in SEEDS:
        m=Profile()
        m.load_state_dict(torch.load(ART/f'profile-{seed}.pt',map_location='cpu',weights_only=True))
        nets.append(m.eval())
    res=torch.zeros(300*len(pages),dtype=torch.float64)
    for x,mask in minibatches(ds,'word',False):
        mask=mask & ((x[:,:,6]-1)%300>=150)
        probs=sum(m(x,hist)[mask].softmax(-1) for m in nets)/len(nets)
        loss=-probs.gather(1,x[:,:,5][mask][:,None]).squeeze(1).double().log2()
        res.scatter_add_(0,x[:,:,6][mask]-1,loss)
    return res.numpy().reshape(-1,300)[:,150:]

if __name__=='__main__':
    train,_=split()
    train_profile(train)
