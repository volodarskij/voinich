"""Brute-force paths with a fresh GRU on every possible segment, plus gradient comparison."""
from renewal import *
def brute():
    torch.manual_seed(10141)
    ss=['oeaoyd','eda','qr']
    x=Lattice(ss,list(ABC))
    net=Open().eval()
    ls,price,post=evaluate(net,x.tokens,x.lengths)
    aa=list(net.parameters())
    grad=torch.autograd.grad(ls,aa)
    exact=[]
    for j,s in enumerate(ss):
        tokens=x.tokens[j:j+1,:len(s)+1]
        context=net.initial(tokens)[0]
        all_paths=[];masks=[]
        for m in range(2**(len(s)-1)):
            chosen=[i for i in range(1,len(s)) if m>>(i-1)&1]
            score=context[len(s),-1]
            for a,b in zip([0]+chosen,chosen+[len(s)]):
                first=tokens[0,a+1]
                score=score+context[a,first]
                pred=net.local(net.emb(tokens[:,a+1:b+1]))[0]
                logq=net.next(pred)[0].log_softmax(-1)
                for k in range(b-a-1):score=score+logq[k,tokens[0,a+k+2]]
                score=score+logq[-1,-1]
            masks.append([i in chosen for i in range(1,len(s))])
            all_paths.append(score)
        probs=torch.stack(all_paths)
        q=(probs.softmax(0).detach().numpy()[:,None]*np.array(masks)).sum(0)
        assert np.allclose(q,post[j,1:len(s)].sum(-1),atol=2e-6)
        exact.append(-probs.logsumexp(0))
        assert abs(float(exact[-1].detach())/math.log(2)-price[j])<1e-5
    check=torch.autograd.grad(sum(exact)/sum(map(len,ss)),aa)
    assert max(float((a-b).abs().max()) for a,b in zip(grad,check))<1e-5
    print('GRU direct recomputation and gradients OK.')

@torch.no_grad()
def causal(ed):
    for seed in SEEDS:
        net=Open()
        net.load_state_dict(torch.load(path(ed,seed),weights_only=True,map_location='cpu')['state'])
        net.eval()
        g=Lattice([max(arrays(ed,'test'),key=len)],list(ABC))
        before=net(g.tokens,g.lengths)[0]
        for j in (1,7,18,31):
            x=g.tokens.clone(); x[:,j+1:]=(x[:,j+1:]+7)%len(ABC)
            after=net(x,g.lengths)[0]
            idx=np.arange(len(before[0]))[:,None]+np.arange(1,L+1)<=j
            assert torch.equal(before[:,idx],after[:,idx])
    print(ed,'fixed segment probabilities independent of symbols after segment.')
if __name__=='__main__':
    brute()
    for ed in ('ZL','IT'):causal(ed)
