"""Frozen contextual predictor. Replace histories by matched ones from another paragraph."""
from analyse import *
from torch.nn.utils.rnn import pack_padded_sequence, pad_packed_sequence

def tensorize(pages):
    # [page,paragraph,line,column] ordering
    mat,lens=encode(pages,'word')
    order=((mat[:,0,6]-1)% (len(pages)*300)).argsort()
    return mat[order],lens[order]

def run_one(net,ds,indices,hx):
    m,l=ds
    lens=l[indices]
    vals=m[indices,:int(lens.max())]
    inp=pack_padded_sequence(net.emb(vals[:,:,:5]).flatten(2),lens,batch_first=True,enforce_sorted=False)
    out,hx=net.rnn(inp,hx)
    probs=net.out(pad_packed_sequence(out,batch_first=True)[0]).softmax(-1)
    p=probs.gather(2,vals[:,:,5:6]).squeeze(-1)
    return torch.where(vals[:,:,6]!=0,p,1.),hx

def get_loss(nets,ds,idx,hx):
    steps=[run_one(net,ds,idx,h) for net,h in zip(nets,hx)]
    nll=-torch.stack([pr for pr,h in steps]).double().mean(0).log2().sum(1)
    return nll,[h for pr,h in steps]

def shift(hx,by):
    return [tuple(v.reshape(1,-1,6,v.shape[1]//(6*page_count),v.shape[2]).roll(by,2).reshape(v.shape)
                  for v in h) for h in hx]

@torch.no_grad()
def comp(pages,kind,ds):
    nets=[]
    for seed in SEEDS:
        net=Net()
        net.load_state_dict(torch.load(ART/f'{kind}-{seed}.pt',map_location='cpu',weights_only=True))
        nets.append(net.eval())
    span={'line':10,'block':50}[kind]
    idx=torch.arange(len(pages)*300).view(-1,span)
    n=len(idx)
    hx=[(torch.zeros(1,n,56),torch.zeros(1,n,56)) for _ in nets]
    losses=[]
    states=[]
    for j in range(span):
        states.append(hx)
        loss,hx=get_loss(nets,ds,idx[:,j],hx)
        losses.append(loss)
    ref=torch.stack(losses,dim=1).reshape(len(pages),300)
    agreement=np.max(np.abs(ref.numpy()-score(pages,kind)))
    assert agreement<.001, agreement
    print('Reference agreement max abs',kind,agreement,flush=True)
    res={kind+'_true':ref.mean(1).numpy()}
    if kind=='line':
        # At each target insert an unrelated state k words earlier and replay the true suffix.
        for k in [0,1,2,4]:
            for offset in [1,-1]:
                tgt=torch.arange(len(pages)*300)
                tgt=tgt[tgt%10>k]
                init=[]
                for network in range(len(nets)):
                    h=[]
                    for typ in range(2):
                        bank=torch.stack([x[network][typ][0] for x in states],1)
                        swapped=bank.reshape(len(pages),6,50,56).roll(offset,1).reshape(-1,56)
                        h.append(swapped[tgt-k].unsqueeze(0))
                    init.append(tuple(h))
                for j in range(k,-1,-1):
                    loss,init=get_loss(nets,ds,tgt-j,init)
                delta=torch.zeros_like(ref).reshape(-1)
                delta[tgt]=loss-ref.flatten()[tgt]
                res[f'line_keep_{k}']=res.get(f'line_keep_{k}',0)+delta.view(len(pages),-1).mean(1).numpy()/2
    else:
        effect=torch.zeros_like(ref)
        for offset in [1,-1]:
            for j in range(span):
                if j%10==0:
                    hx=shift(states[j],offset)
                loss,hx=get_loss(nets,ds,idx[:,j],hx)
                effect.view(-1,span)[:,j]+=(loss-losses[j])/2
        res['block_break_line']=effect.mean(1).numpy()
        res['block_break_first']=effect.view(len(pages),6,5,10)[:,:,1:,0].mean((1,2)).numpy()
    return res

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('source')
    ap.add_argument('out',type=Path)
    args=ap.parse_args()
    train,control=split()
    if args.source=='internal':
        pages=control
    else:
        pages=load(Path(args.source))
        assert not {p['id'] for p in pages}.intersection(d['id'] for d in train+control)
    page_count=len(pages)
    dest=args.out
    dest.mkdir(parents=True,exist_ok=True)
    ds=tensorize(pages)
    result={k:v for kind in ['line','block'] for k,v in comp(pages,kind,ds).items()}
    langs=np.array([p['lang'] for p in pages])
    rng=np.random.default_rng(801317)
    idx=np.concatenate([rng.choice(ix,size=(40000,len(ix))) for lang in np.unique(langs)
                        for ix in [np.flatnonzero(langs==lang)]],axis=1)
    write(dest,'memory',[dict(metric=k,**ci(v,idx)) for k,v in result.items()])
    write(dest,'memory_pages',[dict(id=p['id'],lang=p['lang'],**{k:v[i] for k,v in result.items()}) for i,p in enumerate(pages)])
