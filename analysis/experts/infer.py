"""Reconstruct probabilities in reading order, then put every position back on the page."""
from network import *
from make_data import write

def location(ed,part,direction,seed):
    return D/f'out/{ed}_{part}_{direction}_{seed}.npz'

def get(ed,part,direction,seed):
    with np.load(location(ed,part,direction,seed)) as z:return dict(z)

def pack(graph,net,direction):
    B=len(graph.lengths)
    pos=np.r_[0,graph.lengths.cumsum()]
    gate=np.empty((pos[-1],E),dtype=np.float32);endgate=np.empty((B,E),dtype=np.float32)
    py=np.empty_like(gate);endprob=np.empty_like(endgate)
    pred=np.empty((pos[-1],),dtype=np.int8)
    best=np.empty_like(gate,dtype=np.int8)
    line=np.empty(B)
    for ix,n,x,edges in graph.batches(batch=48):
        logp,w,z=net(x)
        target=F.pad(x[:,1:],(0,1),value=C-1)
        actual=logp.gather(2,target[:,:,None])[:,:,0].double().numpy()
        if w is not None:
            prob=z.gather(3,target[:,:,None,None].expand(-1,-1,E,1)).squeeze(-1).exp().numpy()
            W=w.numpy()
            guess=logp.argmax(-1).numpy()
            top=z.argmax(-1).numpy()
        for b,j in enumerate(ix):
            k=n[b];dest=slice(pos[j],pos[j+1])
            line[j]=-actual[b,:k+1].sum()/math.log(2)
            if w is None:continue
            order=slice(None,None,1 if direction=='fwd' else -1)
            gate[dest]=W[b,:k][order];endgate[j]=W[b,k]
            py[dest]=prob[b,:k][order];endprob[j]=prob[b,k]
            pred[dest]=guess[b,:k][order];best[dest]=top[b,:k][order]
    result=dict(lengths=graph.lengths,bits=line)
    if net.mode=='moe':
        result.update(gate=gate,endgate=endgate,py=py,endprob=endprob,pred=pred,best=best)
        cost=lambda a,b:-np.log2((a.astype('d')*b).sum(1))
        rebuilt=np.add.reduceat(cost(gate,py),pos[:-1])+cost(endgate,endprob)
        assert np.allclose(rebuilt,line,rtol=1e-6,atol=1e-5)
    return result

@torch.no_grad()
def main(ed,direction,mode):
    for part in (['train','test'] if mode=='moe' else ['test']):
        graph=dataset(ed,part,direction)
        for seed in SEEDS:
            net,meta=restore(ed,direction,mode,seed)
            result=pack(graph,net,direction)
            fn=location(ed,part,direction,seed) if mode=='moe' else D/f'out/{ed}_{mode}_{direction}_{seed}.npz'
            temp=fn.with_suffix('.tmp')
            with temp.open('wb') as f:np.savez_compressed(f,**result)
            temp.replace(fn)
            print(fn.name,meta['params'],float(result['bits'].sum()/graph.lengths.sum()),flush=True)
if __name__=='__main__':main(*sys.argv[1:4])
