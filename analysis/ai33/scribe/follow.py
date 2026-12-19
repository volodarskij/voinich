from prepare import HERE, read, category
from net import data, fit, SEEDS
from score import getrows, tsv, flip
from collections import defaultdict
import sys
import torch, numpy as np

def contexts(edition,positions):
    # Index data only by already-observed P0 lines. Discontinuities interrupt a previous row.
    table={}
    page=defaultdict(list)
    for r in read(edition):
        if r.kind!='P0':continue
        for t in (0,1):
            values=np.array([category(w,t) for w in r.words])
            old=page[r.p,t]
            if old:
                past=np.concatenate([v for _,v in old])
                above=old[-1][1] if old[-1][0]==r.line-1 else []
            else:past,above=[],[]
            def mean(u):
                return np.bincount(u,minlength=7)[1:]/max(len(u),1)
            table[r.name,t]=(mean(above),mean(past))
            old.append((r.line,values))
    return np.stack([table[r['id'].rsplit('.',1)[0],int(r['task'])] for r in positions])

def run(edition,mode):
    d=data(edition)
    folder=HERE/edition
    rows=getrows(folder)
    y=d['y'].numpy()
    q=np.array([r['q'] for r in rows])
    features=contexts(edition,rows)
    full=np.load(folder/(mode+'.npz'))['v'][:,:,:6]
    out=[]
    conds=['line','page','zero']
    for pos,k in enumerate(conds):
        d['heads'].zero_()
        if k!='zero':
            d['heads'][:]=torch.from_numpy(features[:,pos,None,None,:]).float()
        preds=np.zeros_like(full)
        for i,seed in enumerate(SEEDS):
            for f in range(4):
                j,v=fit(mode,d,f,seed)
                preds[i,j]=v[:,:6]
        assert np.allclose(preds.sum(2),1)
        np.savez_compressed(folder/(mode+'_'+k+'.npz'),v=preds)
        for title,mask in [('kt',y<2),('prefix',y>=2)]:
            p=preds.mean(0)[mask].astype(float)
            correct=y[mask]
            loss=-np.log2(p[np.arange(len(p)),correct])
            ref=-np.log2(full.mean(0)[mask][np.arange(len(p)),correct])
            out.append(dict(model=mode,task=title,source=k,n=len(p),bits=round(loss.mean(),6),acc=round((p.argmax(1)==correct).mean()*100,3),gain_over_original=round((ref-loss).mean(),6),**flip(ref-loss,q[mask])))
        print(edition,mode,k,out[-2:],flush=True)
    tsv(folder/('follow_'+mode+'.tsv'),out)
if __name__=='__main__':run(*sys.argv[1:])
