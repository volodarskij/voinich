"""Cross-fit identical weights for all reset conditions. Never carry state across tasks or folds."""
import sys,time,random
import numpy as np
from collections import defaultdict
from inputs import D,LIMITS,load
from models import Reader,tensors,torch,F

MODES=['base','count','rnn','lstm','mamba']
SEEDS=[34,97]
def groups(raw,mask,boundary):
    ix=np.flatnonzero(mask)
    return np.split(ix,np.flatnonzero(np.diff(raw[boundary][ix]))+1)

def batches(parts,train=False,epoch=0):
    chunks=defaultdict(list)
    for section in parts:
        assert len(section) and (len(section)==1 or section[-1]-section[0]+1==len(section))
        a=0
        while a<len(section):
            b=min(len(section),a+160) if train else len(section)
            left=max(0,a-32)
            item=section[left:b]
            chunks[(len(item)-1).bit_length()].append((item,a-left))
            a=b
    result=[]
    rng=random.Random(3400+epoch)
    for k,items in sorted(chunks.items()):
        if train:rng.shuffle(items)
        size=max(1,(1536 if train else 6000)//(2**k))
        for a in range(0,len(items),size):
            block=items[a:a+size]
            width=max(len(row) for row,_ in block)
            index=np.empty((len(block),width),dtype=np.int64)
            valid=np.zeros(index.shape,bool)
            for i,(seq,burn) in enumerate(block):
                index[i,:]=seq[-1]
                index[i,:len(seq)]=seq
                valid[i,burn:len(seq)]=True
            result.append((torch.from_numpy(index),torch.from_numpy(valid)))
    if train:rng.shuffle(result)
    return result

def fit(raw,d,mode,seed,fold):
    tr=raw['fold']!=fold
    parts={name:groups(raw,tr,name) for name in LIMITS}
    torch.manual_seed(seed)
    net=Reader(mode,d)
    opt=torch.optim.AdamW(net.parameters(),lr=.005,weight_decay=.025)
    schedule=torch.optim.lr_scheduler.CosineAnnealingLR(opt,T_max=20,eta_min=.0004)
    for cycle in range(4):
        order=LIMITS.copy()
        random.Random(seed+cycle).shuffle(order)
        for k,name in enumerate(order):
            plans=batches(parts[name],True,cycle*5+k)
            seen=[]
            for idx,good in plans:
                i=idx[good]
                seen.append(i)
                logits=net(d,idx,good)
                loss=F.cross_entropy(logits,d['y'][i],reduction='sum')/950
                opt.zero_grad(set_to_none=True)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(net.parameters(),1.)
                opt.step()
            assert np.array_equal(np.sort(torch.cat(seen).numpy()),np.flatnonzero(tr))
            schedule.step()
    return net.eval()

@torch.inference_mode()
def measure(net,d,parts,p):
    for idx,good in batches(parts):
        i=idx[good].numpy()
        logits=net(d,idx,good)
        p[i]=logits.softmax(-1).numpy()

def run(ed,mode):
    t=time.time()
    raw=load(ed)
    d=tensors(raw)
    folder=D/ed
    (folder/'weights').mkdir(exist_ok=True)
    preds=np.full((2,len(LIMITS),len(raw['y']),6),np.nan,dtype=np.float32)
    for i,seed in enumerate(SEEDS):
        for fold in range(4):
            net=fit(raw,d,mode,seed,fold)
            netname=folder/'weights'/f'{mode}_{seed}_{fold}.pt'
            torch.save(net.state_dict(),netname)
            for k,scope in enumerate(LIMITS):
                measure(net,d,groups(raw,raw['fold']==fold,scope),preds[i,k])
            print(ed,mode,seed,fold,round(time.time()-t,1),flush=True)
    assert np.isfinite(preds).all() and np.allclose(preds.sum(-1),1)
    assert not preds[:,:,~d['valid'].numpy()].any()
    if mode=='base': assert np.max(abs(preds-preds[:,:1]))<2.e-6
    np.savez_compressed(folder/(mode+'.npz'),p=preds)
if __name__=='__main__':
    for m in sys.argv[2:]:run(sys.argv[1],m)
