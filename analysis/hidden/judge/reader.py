"""Blind reader for fixed 30x10 EVA pages. Needs the public ZL0 weights and PyTorch."""
from pathlib import Path
import argparse, csv, json, re
import numpy as np
import torch

ABC='oeaydiklrtnqshcpfmg'
EOS=len(ABC)
WEIGHTS=Path(__file__).resolve().parents[2]/'reverse/neural/weights/ZL_0.pt'

def load_model():
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    model=torch.nn.Module()
    model.embedding=torch.nn.Embedding(EOS+2,24)
    model.memory=torch.nn.LSTM(32,96)
    model.readout=torch.nn.Linear(96,EOS+1)
    state=torch.load(WEIGHTS,map_location='cpu',weights_only=True)['params']
    model.load_state_dict(state)
    return model.eval().double()

def inputs(page):
    assert page['lang'] in 'AB' and len(page['lines'])==30
    flags=[]
    words=[]
    for j,line in enumerate(page['lines']):
        assert len(line)==10
        top,last=(j%5==0),(j%5==4)
        for i,w in enumerate(line):
            assert w and all(ch in ABC for ch in w)
            words.append(w)
            flags.append([page['lang']=='A',page['lang']=='B',i==0,i==9,top,last,i==0 and top,i==9 and last])
    y=np.array([(ABC+' ').index(c) for c in ' '.join(words)+' '])
    c=np.roll(y,1)
    return np.column_stack((c,np.asarray(flags)[(c==EOS).cumsum()-1])),y

@torch.inference_mode()
def predict(net,batch):
    pair=[inputs(page) for page in batch]
    ins=torch.nn.utils.rnn.pad_sequence([torch.from_numpy(a) for a,b in pair])
    f=torch.cat((net.embedding(ins[:,:,0]),ins[:,:,1:].double()),-1)
    logits=net.readout(net.memory(f)[0])
    logits[:,:,EOS].masked_fill_(ins[:,:,0]==EOS,-torch.inf)
    raw=logits.softmax(-1).numpy()
    basis=np.eye(EOS+1)
    for j,(a,y) in enumerate(pair):
        p=np.empty((len(y),EOS+1))
        for c in range(EOS+1):
            ii=np.flatnonzero(a[:,0]==c)
            if not len(ii):continue
            base=raw[ii,j]
            obs=basis[y[ii]]
            n=obs.cumsum(0)-obs
            e=base.cumsum(0)-base
            p[ii]=base*(4+n)/(4+e)
        yield y,p/p.sum(1,keepdims=True),a[:,0]==EOS

def arith(y,p,nbits=512):
    """Integer interval refinement to read the common prefix up to nbits."""
    cnt=np.maximum(p>0,np.rint(p*32768)).astype('int64').cumsum(1)
    lo,hi=0,1<<(nbits+128)
    for symbol,bounds in zip(y,cnt):
        width=hi-lo
        total=int(bounds[-1])
        left=int(bounds[symbol-1]) if symbol else 0
        right=int(bounds[symbol])
        lo,hi=lo+width*left//total,lo+width*right//total
        if hi-lo<1<<80:break
    valid=nbits+128-(lo^(hi-1)).bit_length()
    n=min(nbits,valid)//8
    return (lo>>(nbits+128-n*8)).to_bytes(n,'big')

def phrase(stream):
    if not stream or not 1<=stream[0]<len(stream):return ''
    try:txt=stream[1:1+stream[0]].decode()
    except UnicodeDecodeError:return ''
    return txt if re.fullmatch(r'[А-ЯЁа-яё ,.?!"\-]+',txt) and len(txt)>3 and re.search('[а-яёА-ЯЁ]{2}',txt) else ''

def streams(y,p,bos):
    b=y[bos]%2
    pr=p[bos,1::2].sum(1)
    ll=np.log(.5/np.where(b,pr,1-pr))
    return np.packbits(b[:len(b)//8*8]).tobytes(),arith(y,p),ll

def rows(pages):
    net=load_model()
    for j in range(0,len(pages),24):
        batch=pages[j:j+24]
        for page,(y,p,bos) in zip(batch,predict(net,batch)):
            bits,code,ll=streams(y,p,bos)
            yield page['id'],bits,code,ll

def read(path):
    return [json.loads(x) for x in Path(path).read_text().splitlines() if x.strip()]

def checked_phrase(stream):
    import zlib
    if not stream:return ''
    n=stream[0]
    if n==0 or len(stream)<n+5:return ''
    data=stream[1:n+1]
    if zlib.crc32(data).to_bytes(4,'big')!=stream[n+1:n+5]:return ''
    try:txt=data.decode('utf-8')
    except UnicodeDecodeError:return ''
    return txt if txt.isprintable() and re.search('[а-яёА-ЯЁ]',txt) else ''

def predictions(pages):
    for pid,bits,code,ll in rows(pages):
        byword=checked_phrase(bits)
        byinterval=checked_phrase(code)
        evidence=ll[:280].sum()
        if byword or byinterval:
            score=2
            label='parity' if byword else 'arithmetic'
        elif evidence>=5:
            score=1
            label='parity_candidate'
        else:
            score=0
            label='unresolved'
        yield [pid,score,byword or byinterval,label,f'{evidence:.6f}']

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('input',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    pages=read(args.input)
    if args.input.resolve()==args.output.resolve():parser.error('input and output must be different')
    out=list(predictions(pages))
    with args.output.open('w',encoding='utf-8',newline='') as f:
        writer=csv.writer(f,delimiter='\t',lineterminator='\n')
        writer.writerow(['id','score','message','method','parity_llr'])
        writer.writerows(out)

if __name__=='__main__':main()
