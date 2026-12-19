"""Replay the three frozen readers of the previous experiment, rebuilding all features from each book."""
import csv,sys,random
import numpy as np
from corpus import pages,ROOT,FOLDS,read_book,save,actual,write,validate
sys.path.insert(0,str(ROOT.parent/'memory'/'sequence'))
from inputs import D,read,hide,styles,lctx,frame_code,LIMITS,NAMES
from models import torch,tensors,Reader
from train import groups,batches,SEEDS
from functools import lru_cache

@lru_cache(maxsize=50000)
def frame(mask):return frame_code(mask)
def build_raw(lines,book):
    limits=np.zeros(3,dtype=int)
    prev=None
    indices=[[],[]]
    for row,i in lines:
        words=book[row.p][i]
        t=3 if row.p!=prev else 2 if row.start or end else 1
        limits[:t]+=1
        prev=row.p
        end=row.end
        for j,w in enumerate(words):
            for task in (0,1):
                hit=hide(w,task)
                if hit is None:continue
                mask,y=hit
                gap=int(j>0 and row.cuts[j-1]=='<->')
                indices[task].append((task,row.q,y+task*2,*limits,frame(mask),lctx(words,j,task),styles(row,j,task,gap)))
    keys=['task','q','y','line','paragraph','page','x','ctx','style']
    arrays={k:np.asarray(v,dtype='float32' if k in ('style','ctx') else None)
            for k,v in zip(keys,zip(*(indices[0]+indices[1])))}
    for k in keys[3:6]:arrays[k]+=100000*arrays['task']
    return arrays

@torch.inference_mode()
def measure(raw,nets,ed):
    d=tensors(raw)
    y=raw['y']
    pred=np.full((3,len(y)),np.nan)
    for f,fold in enumerate(FOLDS):
        mask=np.isin(raw['q'],list(fold))
        if f not in nets:
            nets[f]=[]
            for m in ['rnn','lstm','mamba']:
                for seed in SEEDS:
                    net=Reader(m,d)
                    net.load_state_dict(torch.load(D/ed/'weights'/f'{m}_{seed}_{f}.pt',map_location='cpu',weights_only=True))
                    nets[f].append(net.eval())
        for k,sc in enumerate(LIMITS[:3]):
            for idx,good in batches(groups(raw,mask,sc)):
                ix=idx[good].numpy()
                p=sum(net(d,idx,good).softmax(-1).double() for net in nets[f])/6
                pred[k,ix]=p.numpy()[np.arange(len(ix)),y[ix]]
    assert np.isfinite(pred).all() and (pred>0).all()
    return -np.log2(pred)

def shuffled(ed,seed,ps):
    book=actual(ps)
    rng=random.Random(2222+seed+300*(ed=='IT'))
    for lines in book.values():
        words=[w for row in lines for w in row if w]
        rng.shuffle(words)
        for row in lines:
            for j,w in enumerate(row):
                if w:row[j]=words.pop()
        assert not words
    save(ed,'scramble',seed,book)
    return book

def generate(ed,models):
    ps=pages(ed)
    lookup={r.name:r for r in read(ed) if r.kind=='P0'}
    lines=[(lookup[r['id']],i) for p in ps for i,r in enumerate(p['lines'])]
    nets={}
    loc=ROOT/'probes'/ed
    loc.mkdir(exist_ok=True,parents=True)
    for name in models:
        rec=[]
        for s in range(1 if name=='real' else 6):
            book=actual(ps) if name=='real' else shuffled(ed,s,ps) if name=='scramble' else read_book(ed,name,s)
            validate(ps,book)
            raw=build_raw(lines,book)
            bits=measure(raw,nets,ed)
            for t,tag in enumerate(NAMES):
                for q in ['all',*sorted(set(raw['q']))]:
                    k=raw['task']==t
                    if q!='all':k&=raw['q']==q
                    if not k.any():continue
                    a,b,c=bits[:,k].mean(axis=1)
                    rec.append(dict(ed=ed,model=name,seed=s,task=tag,q=q,n=int(k.sum()),line=a,paragraph=b,page=c,
                                    paragraph_gain=a-b,page_gain=b-c))
        write(loc/(name+'.tsv'),rec)
        print(ed,name,[(t,round(float(np.mean([r['paragraph_gain'] for r in rec if r['q']=='all' and r['task']==t])),7)) for t in NAMES],flush=True)

if __name__=='__main__':generate(sys.argv[1],sys.argv[2:])
