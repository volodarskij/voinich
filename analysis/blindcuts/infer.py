"""One-way prediction for the whole line and a separate, retrospective analysis of its hidden boundaries."""
from model import *
from prepare import write

def restore(ed,mode,seed):
    state=torch.load(D/f'net/{ed}_{mode}_{seed}.pt',map_location='cpu',weights_only=True)
    net=Net(len(state['units']),state['width'])
    net.load_state_dict(state.pop('state'))
    return net.eval(),state

def vit(P,n):
    # Max-product path over legal blocks. Index 0 is the first position.
    B,T,M=P.shape
    logw=np.log(P,where=P>0,out=np.full_like(P,-np.inf))
    V=np.full((B,T+1),-np.inf); V[:,0]=0
    prev=np.zeros((B,T+1),dtype=int)
    for t in range(1,T+1):
        k=np.arange(1,min(M,t)+1)
        links=V[:,t-k]+logw[:,t-k,k-1]
        prev[:,t]=k[links.argmax(1)]
        V[:,t]=links.max(1)
    cuts=np.zeros((B,T),dtype=bool)
    for i,pos in enumerate(n):
        while pos:
            pos-=prev[i,pos]
            if pos:cuts[i,pos]=True
    return cuts

@torch.no_grad()
def predict(graph,net=None,prior=None,do_vit=False):
    bits=np.zeros(len(graph.lengths))
    probs=[None]*len(bits);paths=[None]*len(bits)
    for ix,n,x,edges in graph.batches(batch=48):
        if net is not None:
            logp=net(x)
            used=logp[:,:-1].gather(2,torch.from_numpy(edges.clip(0)))
            p=np.exp(used.numpy().astype('d'))*(edges>=0)
            end=logp[torch.arange(len(n)),n,-1].double().numpy()
        else:
            p=prior[edges]*(edges>=0)
            end=math.log(prior[-1])
        score,post=fb(p,n)
        bits[ix]=-(score+end)/math.log(2)
        q=post.sum(-1)
        assert np.allclose(q[:,0],1) and q.min()>=0 and q.max()<=1+1e-8
        if do_vit:cuts=vit(p,n)
        for k,r in enumerate(ix):
            probs[r]=np.clip(q[k,1:n[k]],0.,1.)
            if do_vit:paths[r]=cuts[k,1:n[k]]
    return bits,probs,paths

def mask(p):return ''.join('1' if x>=.5 else '0' for x in p)
def serialize(p):return ' '.join(map(str,p))

def run(ed,mode):
    seq=arrays(ed,'test')
    ids=[r['id'] for r in read(D/f'data/{ed}_test.tsv')]
    seeds=SEEDS[:1] if ed=='toy' or mode=='large' else SEEDS
    records=[dict(id=k) for k in ids]
    price=[];results=[];stats=[]
    for seed in seeds:
        net,params=restore(ed,mode,seed)
        if seed==seeds[0]:
            units=params['units']
            assert units==lexicon(arrays(ed,'train'),mode)
            graph=Lattice(seq,units)
            if mode=='hidden':
                base,unigram,_=predict(graph,prior=np.array(params['init']))
        assert units==params['units']
        bits,boundaries,paths=predict(graph,net=net,do_vit=seed==seeds[0] and mode=='hidden')
        if seed==seeds[0] and mode=='hidden':best=paths
        results.append(boundaries); price.append(bits)
        stats.append(dict(seed=seed,params=params['params'],curve=serialize(params['curve']),bpc=bits.sum()/graph.lengths.sum()))
    for i,r in enumerate(records):
        if mode in ('hidden','large','hybrid'):
            probs=[v[i] for v in results]
            mean=np.mean(probs,axis=0)
            r.update(prob=serialize(mean),mask=mask(mean))
            if mode=='hidden':
                r.update(em_prob=serialize(unigram[i]),em_bits=base[i],viterbi=mask(best[i]))
                for seed,p in zip(seeds,probs):r['mask'+str(seed)]=mask(p)
        r.update(bits=np.mean([v[i] for v in price]))
        for seed,v in zip(seeds,price):r['bits'+str(seed)]=v[i]
    file=D/'out'/(ed+('' if mode=='hidden' else '_'+mode)+'.tsv')
    write(file,records)
    write(D/'out'/f'{ed}_{mode}_runs.tsv',stats)
    print(ed,mode,'bits/char',*[round(s['bpc'],6) for s in stats],flush=True)

if __name__=='__main__':run(*sys.argv[1:3])
