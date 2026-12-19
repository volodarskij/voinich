"""Estimate next signs, then try the same two known reading rules for each distribution.
The only accesses to the actual network are for the reference and sensitivity tests.
"""
from models import *
import zlib

SMOOTH=(.5,1,2,3,4,5,6,8,16,32,64,None)
ROUNDS=(8,10,12,14,16,18,20,22,24)
BATCH=10
TYPES=('author','raw','lstm','lstm_raw','conv','counts')
EYE=np.eye(END+1)

def author():
    params=torch.load(ROOT.parent/'reverse/neural/weights/ZL_0.pt',map_location='cpu',weights_only=True)['params']
    net=Net('lstm')
    net.load_state_dict(params)
    return net.double().eval()

def clone(family,seed):
    net=Net(family)
    net.load_state_dict(torch.load(ROOT/'fit'/f'{family}_{seed}.pt',map_location='cpu',weights_only=True))
    return net.double().eval()

@torch.inference_mode()
def batches(pages,networks,limit=None):
    for i in range(0,len(pages),BATCH):
        batch=pages[i:i+BATCH]
        words=[encode(p)[:limit] for p in batch]
        xs=nn.utils.rnn.pad_sequence(words)[:,:,:-1]
        logits={k:np.mean([model(xs)[0].softmax(-1).numpy() for model in nets],axis=0) for k,nets in networks.items()}
        for j,(page,x) in enumerate(zip(batch,words)):
            yield page,x[:,0].numpy(),x[:,-1].numpy(),{k:v[:len(x),j] for k,v in logits.items()}

def history(c,y,raw):
    observed=np.empty_like(raw)
    expected=np.empty_like(raw)
    for prev in range(END+1):
        ids=np.flatnonzero(c==prev)
        if not len(ids):continue
        observed[ids[0]]=0
        expected[ids[0]]=0
        observed[ids[1:]]=EYE[y[ids[:-1]]].cumsum(0)
        expected[ids[1:]]=raw[ids[:-1]].cumsum(0)
    return observed,expected

def adjust(raw,hist,b=4):
    if b is None:return raw
    n,e=hist
    q=raw*(b+n)/(b+e)
    return q/q.sum(1,keepdims=True)

def quantize(p,c):
    w=np.maximum(1,(p*32768+.5).astype(np.int64))
    w[c==END,END]=0
    return w

def distribution(w):
    return w/w.sum(1,keepdims=True)

def loss(p,y):
    return -np.log2(p[np.arange(len(y)),y]).sum()

def interval(w,y):
    lo,hi=0,1<<512
    for target,cuts in zip(y,w.cumsum(1)):
        width=hi-lo
        total=int(cuts[-1])
        hi=lo+width*int(cuts[target])//total
        if target:lo+=width*int(cuts[target-1])//total
        if hi-lo<1<<64:break
    bits=512-(lo^(hi-1)).bit_length()
    if bits<280:raise ValueError('Insufficient precision')
    return (lo>>232).to_bytes(35,'big')

def checked(data):
    n=data[0]
    if 1<=n<=30:
        payload=data[1:n+1]
        if zlib.crc32(payload).to_bytes(4,'big')==data[1+n:5+n]:
            try:return payload.decode('utf-8')
            except UnicodeDecodeError:pass
    return ''

def counts():
    num=np.full((2,END+1,END+1),.5)
    for r in read(ROOT/'public/train.jsonl'):
        a=encode(r).numpy()
        np.add.at(num[int(r['lang']=='B')],(a[:,0],a[:,-1]),1.)
    num[:,END,END]=0.
    return num/num.sum(-1,keepdims=True)

def calibrate():
    train=read(ROOT/'public/train.jsonl')
    rows=[]
    for item,c,y,r in batches(train,{'author':[author()]}):
        raw=r['author']
        state=history(c,y,raw)
        for b in SMOOTH:
            q=distribution(quantize(adjust(raw,state,b),c))
            rows.append(dict(id=item['id'],lang=item['lang'],b=b if b else 'off',steps=len(y),bits=loss(q,y)))
    write(ROOT/'out/calibration.tsv',rows)
    summary=[]
    for b in SMOOTH:
        s=[r for r in rows if r['b']==(b or 'off')]
        summary.append(dict(b=b or 'off',bpc=sum(x['bits'] for x in s)/sum(x['steps'] for x in s)))
    write(ROOT/'out/strength.tsv',summary)
    print(summary,flush=True)

def score_page(page,mode,y,c,p,ref):
    w=quantize(p,c)
    q=distribution(w)
    common=dict(id=page['id'],model=mode)
    refq=distribution(ref)
    common.update(signs=len(y),bits=loss(q,y),tv=np.abs(q-refq).sum()/2,
                  agree=(q.argmax(1)==refq.argmax(1)).sum())
    bos=(c==END)
    bits=y[bos][:280]%2
    pr=q[bos][:280,1::2].sum(1)
    llr=np.log(.5/np.where(bits,pr,1-pr)).sum()
    a=np.packbits(bits).tobytes()
    b=interval(w,y)
    hits=[(name,s) for name,packet in [('parity',a),('interval',b)] if (s:=checked(packet))]
    method,text=hits[0] if len(hits)==1 else ('none','')
    common.update(method=method,message=text,llr=llr,score=2 if text else int(llr>=5),
                  first_k=int(y[0]==ABC.index('k')),stream=b.hex())
    return common

def evaluate():
    train_counts=counts()
    pages=read(ROOT/'public/test.jsonl')
    models={f:[clone(f,k) for k in SEEDS] for f in ('lstm','conv')}
    models['author']=[author()]
    rows=[]
    grid=[]
    for page,c,y,r in batches(pages,models):
        q=adjust(r['author'],history(c,y,r['author']))
        ref=quantize(q,c)
        probs=dict(author=q,raw=r['author'],lstm=adjust(r['lstm'],history(c,y,r['lstm'])),
                   lstm_raw=r['lstm'],conv=r['conv'],counts=train_counts[int(page['lang']=='B'),c])
        for method,p in probs.items():
            rows.append(score_page(page,method,y,c,p,ref))
        state=history(c,y,r['author'])
        for b in SMOOTH:
            p=distribution(quantize(adjust(r['author'],state,b),c))
            grid.append(dict(id=page['id'],lang=page['lang'],b=b or 'off',steps=len(y),bits=loss(p,y)))
    write(ROOT/'out/forecasts.tsv',rows)
    write(ROOT/'out/test_strength.tsv',grid)
    print('Forecasts',len(rows),flush=True)

def sensitivity():
    pages=read(ROOT/'public/test.jsonl')
    rows=[]
    for digits in ROUNDS:
        model=author()
        with torch.no_grad():
            for param in model.parameters():
                param.mul_(2**digits).round_().div_(2**digits)
        for page,c,y,r in batches(pages,{'rounded':[model]},limit=700):
            q=adjust(r['rounded'],history(c,y,r['rounded']))
            buf=interval(quantize(q,c),y)
            rows.append(dict(id=page['id'],digits=digits,stream=buf.hex(),message=checked(buf)))
        print('Precision',digits,flush=True)
    write(ROOT/'out/rounded.tsv',rows)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('step',choices=['calibrate','evaluate','sensitivity'])
    globals()[p.parse_args().step]()
