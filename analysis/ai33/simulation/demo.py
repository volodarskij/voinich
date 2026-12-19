"""Re-encode ONLY the k/t choices on a copy of the word frames. All data stay local."""
import sys, random, json, csv, zipfile, zlib, hashlib, math
from pathlib import Path
from unittest.mock import patch
import torch
import numpy as np
from torch.nn import functional as F
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'scribe'))
import net
import prepare as pr
from iv import read
N=512
L=4096
MESSAGE='Семь листьев.'
def fit_models():
    data=net.data('ZL')
    out=[]
    original=net.Writer
    def capture(*args):
        model=original(*args)
        out.append(model)
        return model
    with patch.object(net,'Writer',capture):
        for seed in net.SEEDS:
            net.fit('SPAM',data,0,seed)
    assert len(out)==2
    return out

def skeleton():
    # The answer letters in these positions are removed before any generation.
    rows=[]
    original=''
    boxes={}
    ids=[]
    with zipfile.ZipFile(pr.BASE/'stage30/refs/explorer.zip') as archive:
        for r in read('ZL'):
            if r.q!='T' or r.kind!='P0': continue
            if not rows or rows[-1].p!=r.p:
                d=json.loads(archive.read('data/v1/folio/'+r.p+'.json'))
                boxes.update({v[0]:v[2] for v in d['words'] if v[2]})
            rows.append(r)
            for i,w in enumerate(r.words):
                v=pr.hide(w,0)
                if v:
                    original+='kt'[v[1]]
                    r.words[i]=v[0]
                    ids.append(r.name+'.w'+str(i+1))
                    if len(ids)==N:return rows,boxes,ids,original
    raise ValueError('too few positions')
def record(r,i,s,prev,boxes,hist):
    mem=[[0,0]]*pr.NBACK
    for a,(old,line) in enumerate(hist[-pr.NBACK:][::-1]):
        obs=pr.hide(old,0)
        if obs:
            u,v=obs
            match=1 if u==s else 2 if pr.near(s,u) else 0
            if match:mem[a]=[v+1,match+2*(r.line!=line)]
    m=torch.tensor([mem])
    types=m[:,:,1]
    sp=torch.tensor([[v[0] for v in pr.previous(r,i,0,prev,boxes)]])
    z=pr.styles(r,i,0,int(i>0 and r.cuts[i-1]=='<->'))
    return dict(z=torch.Tensor([z]),c=torch.Tensor([pr.lctx(r.words,i,0)]),
        form=F.one_hot(torch.tensor([pr.frame_code(s)]),pr.K).flatten(1).float(),
        valid=torch.tensor([[True,True,False,False,False,False]]),
        heads=F.one_hot(sp,7)[:,:,:,1:].float(),
        sources=F.one_hot(m[:,:,0],7)[:,:,1:].float(),
        ptype=torch.stack([(types==1)|(types==3),(types==2)|(types==4)],1),
        features=torch.stack([(types>2).float(),torch.linspace(0,1,pr.NBACK).expand_as(types)],2))
def prefix(bits,probs):
    lo,hi=0,1<<L
    for ch,p in zip(bits,probs,strict=True):
        mid=lo+(hi-lo)*p//64
        if ch=='k':hi=mid
        else:lo=mid
    n=L-(lo^(hi-1)).bit_length()
    return n,lo.to_bytes(L//8,'big')[:n//8]
def message(raw):
    if not raw or not (1<=raw[0]<=200) or len(raw)<raw[0]+5:return
    size=raw[0]
    payload=raw[1:size+1]
    if zlib.crc32(payload).to_bytes(4,'big')==raw[size+1:size+5]:
        return payload.decode('utf-8')
def encode(txt):
    b=txt.encode('utf-8')
    return bytes([len(b)])+b+zlib.crc32(b).to_bytes(4,'big')

@torch.inference_mode()
def produce(models,template,mode,point=None,given=None):
    import copy
    rows,boxes,ids,original=template
    rows=copy.deepcopy(rows)
    out=''
    probabilities=[]
    live=[]
    prev=None
    starts=[]
    near=[]
    lo,hi=0,1<<L
    for r in rows:
        if prev is None or prev.p!=r.p:hist=[]
        last=None
        for i,s in enumerate(r.words):
            if '*' in s:
                j=len(out)
                assert ids[j]==r.name+'.w'+str(i+1)
                features=record(r,i,s,prev,boxes,hist)
                p=np.mean([float(model(features,torch.tensor([0]))[0][0,0]) for model in models])
                live.append(float(p))
                pk=int(np.clip(round(p*64),2,62)) if mode=='SPAM' else 32
                probabilities.append(pk)
                mid=lo+(hi-lo)*pk//64
                bit=given[j] if given is not None else 'kt'[int(point>=mid)]
                if bit=='k':hi=mid
                else:lo=mid
                out+=bit
                if i==0:starts.append(bit=='t')
                if last is not None and i-last[0]<=3:near.append(bit==last[1])
                last=(i,bit)
                r.words[i]=s.replace('*',bit)
                if len(out)==N:break
            hist.append((r.words[i],r.line))
        prev=r
    assert len(out)==N
    price=-np.mean([math.log2(p if b=='k' else 1-p) for p,b in zip(live,out)])
    n,raw=prefix(out,probabilities)
    return dict(bits=out,pk64=','.join(map(str,probabilities))),dict(n=n,read=message(raw),
                n_t=out.count('t'),first_t=sum(starts),n_first=len(starts),repeat=sum(near),n_near=len(near),
                price=round(float(price),5),changes=sum(a!=b for a,b in zip(out,original))),live

def run():
    models=fit_models()
    template=skeleton()
    rng=random.Random(301312)
    names={}
    ans={}
    payload=encode(MESSAGE)
    data=int.from_bytes(payload+rng.randbytes(L//8-len(payload)),'big')
    randomdata=rng.getrandbits(L)
    for mode in ('SPAM','half'):
        for what,code in [('known',data),('random',randomdata)]:
            challenge,metrics,_=produce(models,template,mode,point=code)
            name=mode+'_'+what
            names[name]=challenge
            ans[name]=metrics
            assert metrics['read']==(MESSAGE if what=='known' else None)
            audited,_,_=produce(models,template,mode,given=challenge['bits'])
            assert audited==challenge
    bad=names['SPAM_known']['bits']
    bad=bad[:43]+('k' if bad[43]=='t' else 't')+bad[44:]
    for name,bits in [('original',template[3]),('damaged',bad)]:
        names[name],ans[name],live=produce(models,template,'SPAM',given=bits)
        assert ans[name]['read'] is None
        if name=='original':
            a=np.load(pr.HERE/'ZL'/'SPAM.npz')
            with open(pr.HERE/'ZL'/'positions.tsv') as f:
                examples=[i for i,r in enumerate(csv.DictReader(f,delimiter='\t')) if r['q']=='T' and r['task']=='0'][:N]
            delta=max(abs(a['v'][:,examples,0].mean(0)-np.array(live)))
            assert delta<1e-5,delta
            ans[name]['max_difference']=float(delta)
    order=list(names)
    rng.shuffle(order)
    with open(HERE/'challenge.tsv','w') as stream:
        writer=csv.DictWriter(stream,fieldnames=['id','bits','pk64'],delimiter='\t',lineterminator='\n')
        writer.writeheader()
        for i,k in enumerate(order):
            ans[k]['id']=str(i+1)
            writer.writerow(dict(id=str(i+1),**names[k]))
    (HERE/'result.json').write_text(json.dumps(ans,ensure_ascii=False,indent=2)+'\n')
    (HERE/'positions.txt').write_text('\n'.join(template[2])+'\n')
    print(ans)
if __name__=='__main__':run()
