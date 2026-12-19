"""Brute-force tests on short strings and one-way masking tests on trained weights."""
from infer import *

def paths(seq,units):
    if not seq:yield [];return
    for i,w in enumerate(units):
        if seq.startswith(w):
            for tail in paths(seq[len(w):],units):yield [i]+tail

def check_paths():
    words=list(ABC)+['oe','eo','oo','oeo','oeoe']
    ss=['oeo','oeoeoo','o','ooeoe','eoeoe']
    g=Lattice(ss,words)
    torch.manual_seed(437)
    logits=torch.randn(len(ss),g.edges.shape[1]+1,len(words)+1,dtype=torch.double,requires_grad=True)
    net=logits.log_softmax(-1)
    loss,bits=objective(net,g.edges,g.lengths)
    grad=torch.autograd.grad(loss,logits,retain_graph=True)[0]
    scores=[]
    q=collect(net.detach().exp().numpy(),g.edges)
    price,post=fb(q,g.lengths)
    best=vit(q,g.lengths)
    for i,s in enumerate(ss):
        trials=[];masks=[]
        for path in paths(s,words):
            t=0;logp=0;marks=np.zeros(g.edges.shape[1])
            for token in path:
                marks[t]=1;logp=logp+net[i,t,token];t+=len(words[token])
            assert t==len(s)
            trials.append(logp)
            masks.append(marks)
        a=torch.stack(trials)
        expected=(a.softmax(0).detach().numpy()[:,None]*np.array(masks)).sum(0)
        assert np.allclose(expected,post[i].sum(-1))
        assert np.array_equal(best[i,1:],masks[int(a.argmax())][1:])
        sc=torch.logsumexp(a,0)
        assert abs(float(sc.detach())-price[i])<1e-10
        scores.append(sc+net[i,len(s),-1])
    direct=-sum(scores)
    assert abs(float(direct.detach())/math.log(2)-bits)<1e-8
    grad_ref=torch.autograd.grad(direct/g.lengths.sum(),logits)[0]
    assert (grad-grad_ref).abs().max()<1e-7
    print('All paths, end factors, posteriors, Viterbi and gradients match enumeration.')

@torch.no_grad()
def causal(ed,mode):
    for seed in SEEDS if mode!='large' else SEEDS[:1]:
        net,params=restore(ed,mode,seed)
        test=arrays(ed,'test')
        g=Lattice([max(test,key=len),min(test,key=len)],params['units'])
        x=g.tokens
        before=net(x)
        assert torch.allclose(before.exp().sum(-1),torch.ones_like(before[...,0]),atol=2e-6)
        for t in (0,1,7,23,x.shape[1]-3):
            y=x.clone()
            y[0,t+1:]=(y[0,t+1:]+7)%len(ABC)
            y[1,:]=1
            q=net(y)
            assert torch.equal(before[0,:t+1],q[0,:t+1])
            assert torch.allclose(net(x[:1,:t+1])[0],before[0,:t+1],atol=2e-5)
    print(ed,mode,'strict prefix checks passed')

if __name__=='__main__':
    check_paths()
    for ed in ('ZL','IT'):
        for mode in SIZES:causal(ed,mode)
