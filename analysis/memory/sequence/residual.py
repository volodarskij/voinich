"""Nested cross-fitting of the local forecast for a learned sequential calibration layer."""
import numpy as np
from itertools import combinations
from pathlib import Path
import sys
from train import fit,SEEDS,measure,groups,batches
from models import torch,nn,F,Selective,tensors
from inputs import load,D,NAMES
from evaluate import read_probs,loss,check,write
sys.path.insert(0,str(D.parent/'decay'))
from decay import predict

def cross(ed):
    raw=load(ed)
    d=tensors(raw)
    n=len(raw['y'])
    outer=read_probs(ed)['base'][2]
    all_p=np.zeros((4,n,6),np.float32)
    for f in range(4):
        tst=raw['fold']==f
        all_p[f,tst]=outer[tst]
    for f,g in combinations(range(4),2):
        part=dict(raw)
        part['fold']=np.where(raw['fold']==g,f,raw['fold'])
        hold=part['fold']==f
        assert np.array_equal(hold,(raw['fold']==g)|(raw['fold']==f))
        vals=np.zeros((n,6),np.float32)
        for s in SEEDS:
            net=fit(part,d,'base',s,f)
            probs=np.zeros_like(vals)
            measure(net,d,groups(part,hold,'page'),probs)
            vals+=probs/len(SEEDS)
        for out,valid in [(f,g),(g,f)]:
            k=raw['fold']==valid
            all_p[out,k]=vals[k]
    assert np.allclose(all_p.sum(-1),1) and np.all(all_p[:,~d['valid'].numpy()]==0.)
    np.savez_compressed(D/ed/'nested.npz',p=all_p)

class Correct(nn.Module):
    def __init__(self,m):
        super().__init__()
        self.mode=m
        if m=='mamba':
            self.memory=Selective()
            self.memory.proj=nn.Linear(12,24,bias=False)
        elif m=='rnn':
            self.memory=nn.RNN(12,12,batch_first=True)
        else:
            self.memory=nn.LSTM(12,12,batch_first=True)
            with torch.no_grad():
                self.memory.bias_ih_l0[12:24]=torch.linspace(.5,3.8,12)
                self.memory.bias_hh_l0[12:24]=0.
        self.last=nn.Linear(12,6,bias=False)
    def forward(self,v,logp,idx,good):
        h=self.memory(v[idx])
        if self.mode!='mamba':h=h[0]
        u=F.pad(h[:,:-1],(0,0,1,0))
        return logp[idx[good]]+self.last(u[good])

def run(ed,mode):
    raw=load(ed)
    data=tensors(raw)
    base=torch.from_numpy(np.load(D/ed/'nested.npz')['p'])
    final=np.zeros((2,2,len(raw['y']),6),np.float32)
    for f in range(4):
        train=groups(raw,raw['fold']!=f,'page')
        test=groups(raw,raw['fold']==f,'page')
        logp=base[f].clamp_min(1.e-9).log().masked_fill(~data['valid'],-1.e4)
        for context in (0,1):
            v=torch.cat([data['events'],base[f]*context],1)
            for k,seed in enumerate(SEEDS):
                torch.manual_seed(seed)
                net=Correct(mode)
                opt=torch.optim.AdamW(net.parameters(),lr=.009,weight_decay=.02)
                schedule=torch.optim.lr_scheduler.CosineAnnealingLR(opt,16,eta_min=.0006)
                for epoch in range(16):
                    for idx,good in batches(train,True,epoch):
                        pred=net(v,logp,idx,good)
                        val=F.cross_entropy(pred,data['y'][idx[good]],reduction='sum')/950
                        opt.zero_grad(set_to_none=True)
                        val.backward()
                        torch.nn.utils.clip_grad_norm_(net.parameters(),1.)
                        opt.step()
                    schedule.step()
                net.eval()
                with torch.inference_mode():
                    for idx,good in batches(test):
                        pred=net(v,logp,idx,good)
                        final[context,k,idx[good].numpy()]=pred.softmax(-1).numpy()
                torch.save(net.state_dict(),D/ed/'weights'/f'adapt_{mode}_{context}_{seed}_{f}.pt')
    assert np.isfinite(final).all() and np.allclose(final.sum(-1),1.)
    np.savez_compressed(D/ed/('residual_'+mode+'.npz'),p=final)
def score(ed):
    raw=load(ed)
    base=read_probs(ed)['base'][2]
    y=raw['y']
    nets={m:np.load(D/ed/('residual_'+m+'.npz'))['p'].astype(float).mean(1) for m in ['rnn','lstm','mamba']}
    nets['ensemble']=sum(nets.values())/3
    rows=[]
    for t,name in enumerate(NAMES):
        m=raw['task']==t
        q=raw['q'][m]
        sl=slice(2*t,2 if t==0 else 6)
        loc=base[m,sl]
        labels=y[m]-2*t
        freq=predict(loc,labels,raw['page'][m])
        ref=loss(labels,freq['fixed'])
        for key,p in nets.items():
            first=loss(y[m],p[0,m])
            second=loss(y[m],p[1,m])
            rows.append(dict(task=name,model=key,observed_only=round(first.mean(),7),with_expected=round(second.mean(),7),
                        fixed=round(ref.mean(),7),simple4=round(loss(labels,freq['hinf_a4']).mean(),7),
                        accuracy=round((p[1,m].argmax(1)==y[m]).mean()*100,4),
                        vs_fixed=round((ref-second).mean(),7),**check(first-second,q)))
    write(D/ed/'residual.tsv',rows)
if __name__=='__main__':
    ed,action=sys.argv[1:]
    if action=='cross':cross(ed)
    elif action=='score':score(ed)
    else:run(ed,action)
