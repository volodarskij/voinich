"""Generate a closed EVA experiment. All labels, source phrases and random choices stay on the author's side."""
from pathlib import Path
import collections,csv,hashlib,io,json,math,os,sys,zlib
import numpy as np
D=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(D.parent/'reverse/neural'))
from model import ABC,BOS,EOS,torch,restore
from corpus import write
PRIVATE=D/'private'
PUBLIC=D/'public'
METHODS=['none','parity','interval','parity_pad','interval_pad']
NUM=320
NEG=96
NWORDS=300
BITS=512
LIMIT=2**64

def table(rows):
    s=io.StringIO()
    w=csv.DictWriter(s,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    return s.getvalue().encode()
def lines(rows):return ''.join(json.dumps(r,separators=(',',':'))+'\n' for r in rows).encode()
def phrase_packet(text,tail):
    raw=text.encode()
    assert 1<=len(raw)<=30
    head=bytes([len(raw)])+raw+zlib.crc32(raw).to_bytes(4,'big')
    return head+tail[len(head):]
def prepare(entropy):
    assert len(entropy)==32+35*(NUM+NEG)
    rng=np.random.default_rng(int.from_bytes(entropy[:32],'big'))
    words=(PRIVATE/'phrases.txt').read_text().splitlines()
    assert len(words)==len(set(words))==64 and all(14<=len(w.encode())<=30 for w in words)
    rng.shuffle(words)
    records=[]
    for group in range(64+NEG):
        lang='AB'[int(group>=32) if group<64 else int((group-64)%2)]
        for op in (METHODS if group<64 else ['negative']):
            text=words[group] if op not in ('negative','none') else ''
            records.append(dict(id=rng.bytes(8).hex(),lang=lang,block=group,method=op,message=text))
    entries=records[:NUM]
    negative=records[NUM:]
    rng.shuffle(entries)
    rng.shuffle(negative)
    full=entries+negative
    assert len({r['id'] for r in full})==len(full)
    for i,r in enumerate(full):
        pad=entropy[32+i*35:32+(i+1)*35]
        r['pad']=pad.hex()
        tag=r['method']
        msg=r['message']
        sample=rng.bytes(64)
        pkt=phrase_packet(msg,sample) if msg else sample
        if tag.endswith('_pad'):
            pkt=bytes(a^b for a,b in zip(pkt,pad))+pkt[35:]
        r['source']=pkt
    return full,rng

@torch.inference_mode()
def generate(items,rng):
    # Vectorized, one row per page. Inactive rows are never read again.
    model=restore('ZL',0).double().eval()
    n=len(items)
    ix=np.arange(n)
    stage=torch.zeros(n,9,dtype=torch.long)
    stage[:,0]=BOS
    stage[:,1]=torch.tensor([int(r['lang']=='A') for r in items])
    stage[:,2]=1-stage[:,1]
    incoming=np.full(n,BOS)
    bits=np.unpackbits(np.frombuffer(b''.join(r['source'] for r in items),np.uint8).reshape(n,64),axis=1)
    values=[int.from_bytes(r['source'],'big') for r in items]
    lo=[0]*n
    hi=[1<<BITS]*n
    completed=[0]*n
    length=np.zeros(n,int)
    parity=np.array([r['method'].startswith('parity') for r in items])
    writing=set(np.where(~parity)[0].tolist())
    seen=np.zeros((n,BOS+1,EOS+1),np.int32)
    expected=np.zeros_like(seen,dtype=float)
    pos=np.zeros(n,int)
    state=None
    grids=[[['']*10 for _ in range(30)] for _ in range(n)]
    cost=np.zeros(n)
    first_cost=np.zeros(n)
    step=0
    while min(pos)<NWORDS:
        step+=1
        assert step<10000
        active=pos<NWORDS
        left=pos%10==0;right=pos%10==9
        top=pos%50<10;bottom=pos%50>=40
        stage[:,0]=torch.from_numpy(incoming)
        stage[:,3:]=torch.from_numpy(np.stack([left,right,top,bottom,left&top,right&bottom],axis=1))
        logits,state=model(stage.unsqueeze(0),state)
        raw=logits[0].softmax(-1).numpy()
        u=raw*(4+seen[ix,incoming])/(4+expected[ix,incoming])
        u/=u.sum(1,keepdims=True)
        weights=np.maximum(1,(32768*u+.5).astype(np.int64))
        weights[incoming==BOS,EOS]=0
        # Independently sample all free choices, constrained for the parity condition.
        forced=np.flatnonzero(parity&(incoming==BOS)&(pos<280))
        weights[forced]*=(np.arange(EOS+1)%2==bits[forced,pos[forced],None])
        cumulative=weights.cumsum(1)
        total=cumulative[:,-1]
        y=(cumulative<=rng.integers(total)[:,None]).sum(1)
        if writing:
            for j in tuple(writing):
                assert active[j]
                base=lo[j]; width=hi[j]-base
                full=int(total[j])
                # Smallest k with floor(width*C[k]/full)>X-base
                required=((values[j]+1-base)*full+width-1)//width
                k=int(cumulative[j].searchsorted(required))
                hi[j]=base+width*int(cumulative[j,k])//full
                lo[j]=base+width*(int(cumulative[j,k-1]) if k else 0)//full
                assert lo[j]<=values[j]<hi[j] and weights[j,k]>0
                y[j]=k
                if hi[j]-lo[j]<LIMIT:
                    writing.remove(j)
                    completed[j]=step
        assert not np.any((incoming==BOS)&(y==EOS))
        selected=u[ix,y]
        cost[active]-=np.log2(selected[active])
        first_cost[active&(incoming==BOS)]-=np.log2(selected[active&(incoming==BOS)])
        length+=active
        seen[ix,incoming,y]+=1
        expected[ix,incoming]+=raw
        for j in np.flatnonzero(active&(y!=EOS)):
            k=pos[j]
            grids[j][k//10][k%10]+=ABC[y[j]]
        pos+=active&(y==EOS)
        incoming=np.where(y==EOS,BOS,y)
    assert not writing and (pos==300).all()
    for j,r in enumerate(items):
        assert all(w for row in grids[j] for w in row)
        if parity[j]:
            got=[ABC.index(w[0])%2 for line in grids[j] for w in line][:280]
            assert np.array_equal(bits[j,:280],got)
        r.update(steps=length[j],consumed=completed[j],cost=round(cost[j],8),first_cost=round(first_cost[j],8))
    return [dict(id=r['id'],lang=r['lang'],lines=grid) for r,grid in zip(items,grids)]

def build(data):
    items,rng=prepare(data)
    texts=generate(items,rng)
    truth=[]
    for r in items:
        truth.append({k:v for k,v in r.items() if k not in ('source','pad')})
    pads=[{'id':i['id'],'pad':i['pad']} for i in items[:NUM]]
    return {'public/challenge.jsonl':lines(texts[:NUM]),'public/negative.jsonl':lines(texts[NUM:]),
            'private/truth.tsv':table(truth),'private/pads.tsv':table(pads)}

def main():
    source=PRIVATE/'random.bin'
    if '--create' in sys.argv:
        with source.open('xb') as f:f.write(os.urandom(32+35*(NUM+NEG)))
    generated=build(source.read_bytes())
    for name,payload in generated.items():
        dest=D/name
        if '--create' in sys.argv:
            with dest.open('xb') as f:f.write(payload)
        else:assert dest.read_bytes()==payload,name
        print(hashlib.sha256(payload).hexdigest(),name)
if __name__=='__main__':main()
