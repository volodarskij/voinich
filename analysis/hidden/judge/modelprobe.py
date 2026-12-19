"""Equivalent scoring of the public ZL0 feedback model at fixed layout, without loading the training corpus."""
import sys, types, json
from pathlib import Path
import numpy as np
import torch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'reverse/neural'))
stub = types.ModuleType('corpus')
ABC=stub.ABC='oeaydiklrtnqshcpfmg'
stub.FOLDS=('T','MA','GFDON','CEBHSQIJ')
stub.pages=None
sys.modules['corpus']=stub
import model
from model import BOS, EOS, Writer
net=Writer()
net.load_state_dict(torch.load(model.filename('ZL',0),map_location='cpu',weights_only=True)['params'])
net.eval()
def slots(lang):
    return np.array([fl for *_,fl in model.locations(dict(lang=lang,lines=[dict(words=['*']*10, head=i%5==0,end=i%5==4) for i in range(30)]))],int)
def grid(langs):
    return np.stack([slots('A'),slots('B')])[(np.asarray(langs)=='B').astype(int)]
eye=np.eye(EOS+1)
@torch.inference_mode()
def simulate(count,seed=315):
    rng=np.random.default_rng(seed)
    ps=[dict(id='toy%04d'%j,lang='AB'[j%2],lines=[]) for j in range(count)]
    flags=grid([p['lang'] for p in ps])
    r=np.arange(count)
    tick=np.zeros(count,int)
    actual=np.zeros((count,EOS+1,EOS+1))
    exp=np.zeros_like(actual)
    c=np.full(count,BOS)
    words=[[] for j in r]
    st=None
    for _ in range(3000):
        inputs=np.column_stack([c,flags[r,np.minimum(tick,299)]])
        logits,st=net(torch.from_numpy(inputs)[None],st)
        raw=logits[0].double().softmax(-1).numpy()
        pred=raw*(4+actual[r,c])/(4+exp[r,c])
        pred/=pred.sum(1,keepdims=True)
        y=(pred.cumsum(1)<rng.random((count,1))).sum(1)
        actual[r,c,y]+=1
        exp[r,c]+=raw
        for seq,i in zip(words,y): seq.append((ABC+' ')[i])
        c=y
        tick+=y==EOS
        if tick.min()==300:break
    for pg,w in zip(ps,words):
        a=''.join(w).split()
        pg['lines']=[a[k:k+10] for k in range(0,300,10)]
    return ps
@torch.inference_mode()
def predict(pages):
    flags=grid([p['lang'] for p in pages])
    code=np.zeros(256,int)
    for i,c in enumerate((ABC+' ').encode()):code[c]=i
    ys=[code[np.frombuffer((' '.join(x for l in p['lines'] for x in l)+' ').encode(),np.uint8)] for p in pages]
    w=max(map(len,ys))
    y=np.full((len(ys),w),EOS)
    for i,z in enumerate(ys):y[i,:len(z)]=z
    c=np.roll(y,1,1)
    t=(c==EOS).cumsum(1)-1
    inp=np.concatenate([c[:,:,None],flags[np.arange(len(y))[:,None],np.minimum(299,t)]],axis=2)
    raw=net(torch.from_numpy(inp).transpose(0,1))[0].transpose(0,1).double().softmax(-1).numpy()
    actual=np.zeros((len(y),EOS+1,EOS+1))
    exp=np.zeros_like(actual)
    prob=np.empty_like(raw)
    r=np.arange(len(y))
    for j in range(w):
        s=c[:,j]
        prob[:,j]=raw[:,j]*(4+actual[r,s])/(4+exp[r,s])
        actual[r,s,y[:,j]]+=1
        exp[r,s]+=raw[:,j]
    prob/=prob.sum(2,keepdims=True)
    for i,z in enumerate(ys):yield z,t[i,:len(z)],prob[i,:len(z)]
def read(fname):
    return [json.loads(x) for x in Path(fname).read_text().splitlines()]
if __name__=='__main__':
    import time
    start=time.monotonic()
    with open('toy.jsonl','w') as f:
        for i in range(4):
            ps=simulate(192,seed=798+i)
            for j,p in enumerate(ps):
                p['id']='toy%04d'%(i*192+j)
                print(json.dumps(p),file=f)
            print('sim',i,time.monotonic()-start,flush=True)
    for j in range(0,192,48):
        part=list(predict(ps[j:j+48]))
        print('score',j,time.monotonic()-start,flush=True)
