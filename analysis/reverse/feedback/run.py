"""Generate and score character-by-character with causal feedback, including EOS."""
from pathlib import Path
import numpy as np
from collections import Counter
import csv,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'neural'))
from model import torch,restore,locations,encode,ABC,FOLDS,BOS,GAP,EOS
from corpus import pages,layout,save,read_book,write
TAGS=['feedback','layers']
ALPHA=4.
RATE=2**(-1/60)
class Tracker:
    def __init__(self,n,mode):
        self.mode=mode
        self.n=np.zeros((n,EOS+1,EOS+1))
        self.e=np.zeros_like(self.n)
        self.fast=np.zeros((n,EOS+1))
        self.base=np.zeros_like(self.fast)
    def predict(self,rows,c,p):
        u=p*(ALPHA+self.n[rows,c])/(ALPHA+self.e[rows,c])
        u/=u.sum(1,keepdims=True)
        if self.mode=='feedback':return u,u
        v=u*(ALPHA+self.fast[rows])/(ALPHA+self.base[rows])
        return u,v/v.sum(1,keepdims=True)
    def update(self,rows,c,p,u,y):
        self.n[rows,c,y]+=1
        self.e[rows,c]+=p
        if self.mode=='layers':
            self.fast[rows]*=RATE
            self.fast[rows,y]+=1
            self.base[rows]=RATE*self.base[rows]+u

@torch.inference_mode()
def score(net,ps,ed):
    # Evaluate all checkpoints on real text. Use a single state for each page, incl. its gaps.
    seq=[encode(p) for p in ps]
    logits=[net(x[:,None,:-1])[0][:,0].double().softmax(-1).numpy() for x in seq]
    length=np.array([len(x) for x in seq])
    ids=np.arange(len(ps))
    data=torch.nn.utils.rnn.pad_sequence(seq,batch_first=True).numpy()
    raw=np.zeros((*data.shape[:2],EOS+1))
    for j,x in enumerate(logits):raw[j,:len(x)]=x
    mem={name:Tracker(len(ids),name) for name in TAGS}
    bits={name:np.zeros(len(ids)) for name in TAGS+['neural']}
    nn=np.zeros(len(ids),int)
    for i in range(max(length)):
        a=ids[(i<length)&(data[:,i,0]!=GAP)]
        if not len(a):continue
        c=data[a,i,0]
        p=raw[a,i]
        y=data[a,i,-1]
        assert min(y)>=0
        nn[a]+=y==EOS
        scores={'neural':p}
        for name,state in mem.items():
            u,v=state.predict(a,c,p)
            state.update(a,c,p,u,y)
            scores[name]=v
        for name,v in scores.items():bits[name][a]-=np.log2(v[np.arange(len(a)),y])
    return [dict(ed=ed,model=name,q=p['q'],page=p['id'],n=nn[i],bits=values[i])
            for name,values in bits.items() for i,p in enumerate(ps)]

@torch.inference_mode()
def simulate(net,ps,ed,f):
    # Every active item is an independent page. The slot is hidden, including its length.
    paths=[list(locations(p)) for p in ps]
    assert all(w in ('*','') for path in paths for j,i,w,flags in path)
    lengths=np.array(list(map(len,paths)))
    slots=np.zeros((len(paths),max(lengths),9),int)
    for i,path in enumerate(paths):
        for j,(_,_,w,meta) in enumerate(path):slots[i,j]=[BOS if w else GAP,*meta]
    streams=len(paths)*6
    state=None
    readers=[Tracker(streams,name) for name in TAGS]
    # Common random numbers at the same character tick for the two feedback policies.
    rng=np.random.default_rng([593,f,int(ed=='IT')])
    num=streams*len(TAGS)
    active=np.arange(num)
    j=np.zeros(num,int)
    next_symbol=np.full(num,BOS,int)
    data=[[] for _ in active]
    while len(active):
        tick=rng.random(streams)
        page=active%len(ps)
        inputs=slots[page,j[active]].copy()
        gap=inputs[:,0]==GAP
        inputs[~gap,0]=next_symbol[active[~gap]]
        logits,state=net(torch.from_numpy(inputs)[None],state)
        raw=logits[0].double().softmax(-1).numpy()
        chosen=np.full(len(active),GAP,int)
        for k,r in enumerate(readers):
            ii=np.flatnonzero((active//streams==k)&~gap)
            if not len(ii):continue
            aid=active[ii]%streams
            p=raw[ii]
            c=inputs[ii,0]
            u,v=r.predict(aid,c,p)
            cum=v.cumsum(1)
            cum[:,-1]=1.
            y=(tick[aid,None]>=cum).sum(1)
            assert not ((c==BOS)&(y==EOS)).any() and np.all(v[np.arange(len(ii)),y]>0)
            r.update(aid,c,p,u,y)
            chosen[ii]=y
        for a,b in zip(active,chosen):data[a].append(int(b))
        done=(chosen==EOS)|gap
        j[active]+=done
        next_symbol[active]=np.where(done,BOS,chosen)
        keep=j[active]<lengths[page]
        if not keep.all():
            active=active[keep]
            state=tuple(v[:,keep,:].contiguous() for v in state)
    result={(k,s):{} for k in TAGS for s in range(6)}
    for index,arr in enumerate(data):
        j=index%len(ps)
        p=ps[j]
        lines=[['']*len(line['words']) for line in p['lines']]
        tokens=iter(arr)
        for a,b,w,_ in paths[j]:
            if w:
                letters=[]
                for c in tokens:
                    if c==EOS:break
                    letters.append(ABC[c])
                assert letters and c==EOS
                lines[a][b]=''.join(letters)
            else:assert next(tokens)==GAP
        assert next(tokens,None) is None
        result[TAGS[index//streams],index//len(ps)%6][p['id']]=lines
    return result
def run(ed,check):
    rows=[]
    samples={(k,s):{} for k in TAGS for s in range(6)}
    for f,group in enumerate(FOLDS):
        ps=[p for p in pages(ed) if p['q'] in group]
        net=restore(ed,f)
        for key,b in simulate(net,layout(ps),ed,f).items():samples[key].update(b)
        rows+=score(net,ps,ed)
        print(ed,group,flush=True)
    for (m,s),book in samples.items():
        if check:assert read_book(ed,m,s)==book
        else:save(ed,m,s,book)
    qrows=[]
    with (D.parent/'neural/loss.tsv').open() as stream:old={r['q']:float(r['bits']) for r in csv.DictReader(stream,delimiter='\t') if r['ed']==ed}
    for model in TAGS+['neural']:
        for q in sorted(old):
            sub=[r for r in rows if r['q']==q and r['model']==model]
            n=sum(r['n'] for r in sub)
            b=sum(r['bits'] for r in sub)
            if model=='neural':assert abs(b-old[q])<1e-6
            else:qrows.append(dict(ed=ed,model=model,q=q,n=n,bits=b))
    for file,vals in [('pages',rows),('loss',qrows)]:
        path=D/(ed+'_'+file+'.tsv')
        if check:
            with path.open() as stream:
                orig=list(csv.DictReader(stream,delimiter='\t'))
            for a,b in zip(vals,orig,strict=True):
                for key in a:
                    if key=='bits':assert abs(float(a[key])-float(b[key]))<1e-6
                    else:assert str(a[key])==b[key]
        else:write(path,vals)
if __name__=='__main__':run(sys.argv[1],'--check' in sys.argv)
