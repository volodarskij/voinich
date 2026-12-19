"""Intervene on strictly prior labels for each individual prediction."""
import sys
import numpy as np
from models import Reader,torch,tensors
from train import SEEDS
from inputs import D,load,NAMES
from evaluate import read_probs,check,write,loss
MODES=['rnn','lstm','mamba','count']
LAGS=[0,1,2,4,8,16,32,64]
REPEATS=5

def history_id(raw):
    ix=np.arange(len(raw['y']))
    start=np.maximum.accumulate(ix*np.r_[True,np.diff(raw['page'])!=0])
    return ix-start

@torch.inference_mode()
def prob(net,features,fixed,rows,hist,lengths):
    # Histories are right padded with an arbitrary valid token. Query the state at actual length.
    events=features['events'][hist]
    h=net.history(events)[torch.arange(len(rows)),lengths]
    z=net.judge(torch.cat((fixed[rows],h),dim=1))
    return z.masked_fill(~features['valid'][rows],-1e4).softmax(-1).numpy()

@torch.inference_mode()
def build(ed,mode):
    raw=load(ed)
    n=len(raw['y'])
    age=history_id(raw)
    d=tensors(raw)
    out=np.zeros((len(LAGS)+2*REPEATS,n,6),np.float32)
    for f in range(4):
        rows=np.where(raw['fold']==f)[0]
        for seed in SEEDS:
            net=Reader(mode,d)
            net.load_state_dict(torch.load(D/ed/'weights'/f'{mode}_{seed}_{f}.pt',map_location='cpu',weights_only=True))
            net.eval()
            fixed=torch.cat([net.char(d['form']).tanh(),net.near(d['ctx']).tanh(),net.place(d['style']).tanh()],-1)
            rng=np.random.default_rng(30304+f)
            for batch in range(0,len(rows),192):
                jj=rows[batch:batch+192]
                for i,lag in enumerate(LAGS):
                    size=np.minimum(age[jj],lag)
                    col=np.arange(lag+1)[None,:]
                    past=jj[:,None]-size[:,None]+np.minimum(col,size[:,None])
                    assert (raw['page'][past]==raw['page'][jj,None]).all()
                    assert ((past<jj[:,None])==(col<size[:,None])).all()
                    out[i,jj]+=prob(net,d,fixed,jj,past,size)/len(SEEDS)
                for k,keep in enumerate((0,3)):
                    for r in range(REPEATS):
                        permits=col<size[:,None]-keep
                        order=np.argsort(np.where(permits,rng.random(past.shape),2.+col),axis=1)
                        alt=np.take_along_axis(past,order,axis=1)
                        assert np.array_equal(alt[~permits],past[~permits])
                        out[len(LAGS)+k*REPEATS+r,jj]+=prob(net,d,fixed,jj,alt,size)/len(SEEDS)
    with np.load(D/ed/(mode+'.npz')) as file:standard=file['p'][:,2].mean(0)
    assert np.max(abs(out[len(LAGS)-1,age<=64]-standard[age<=64]))<.00003
    assert np.allclose(out.sum(-1),1)
    if mode=='count': assert np.max(abs(out[len(LAGS)-1:]-out[len(LAGS)-1]))<2e-6
    # Retain correct-answer probabilities, plus decisions at each lag.
    np.savez_compressed(D/ed/('order_'+mode+'.npz'),p=out[:,np.arange(n),raw['y']],choice=out.argmax(2).astype('int8'))
    print('done',ed,mode,flush=True)

def score(ed):
    raw=load(ed)
    standard=read_probs(ed)
    probs={m:np.load(D/ed/('order_'+m+'.npz'))['p'].astype(float) for m in MODES}
    probs['ensemble']=sum(probs[m] for m in MODES[:3])/3
    rows=[]
    for m,pr in probs.items():
        losses=-np.log2(pr)
        idx=len(LAGS)
        points={str(l):losses[i] for i,l in enumerate(LAGS)}
        points['all']=loss(raw['y'],standard[m][2])
        points['mixed']=losses[idx:idx+REPEATS].mean(0)
        points['keep3']=losses[idx+REPEATS:].mean(0)
        for t,tag in enumerate(NAMES):
            mask=raw['task']==t
            for key,values in points.items():
                sample=mask.copy()
                delta=values-points['64']
                rows.append(dict(task=tag,model=m,window=key,bits=round(values[sample].mean(),7),
                      gain_over_empty=round((points['0']-values)[sample].mean(),7),
                      **check(delta[sample],raw['q'][sample])))
    write(D/ed/'order.tsv',rows)
if __name__=='__main__':
    ed,mode=sys.argv[1:]
    if mode=='score':score(ed)
    else:build(ed,mode)
