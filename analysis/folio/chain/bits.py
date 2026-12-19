"""Page-local permutation test for variant streams."""
import zlib
import numpy as np
from collections import Counter,defaultdict
from inside_forms import encode,decode,families,FILES,D,read,write

def extract(book):
    rows=read(book)
    sizes=Counter(r.p for r in rows if r.kind=='P0')
    lines=Counter()
    events=[]
    extra=[]
    groups=defaultdict(list)
    for r in rows:
        if r.kind=='P0':lines[r.p]+=1
        for j,w in enumerate(r.words,1):
            if not w:continue
            key,bits=encode(w)
            assert decode(key,bits)==w
            if not bits:continue
            if r.kind=='P0':groups[r.p,key].append(tuple(range(len(events),len(events)+len(bits))))
            i=0
            for pos,f in enumerate(key,1):
                if f not in families:continue
                row=dict(page=r.p,quire=r.q,lang=r.lang,kind=r.kind,loc=r.name+'.w'+str(j),word=w,
                         form=''.join(key),slot=i+1,unit=pos,family=f,bit=bits[i],line=lines[r.p] if r.kind=='P0' else 0,
                         lines=sizes[r.p],word_index=j,words=len(r.words),start=int(r.start))
                (events if r.kind=='P0' else extra).append(row)
                i+=1
    write(D/f'{book}-bits.tsv',events)
    write(D/f'{book}-bits-extra.tsv',extra)
    return events,groups

def stream(events,f,strict=False):
    idx=np.array([i for i,r in enumerate(events) if f=='all' or r['family']==f])
    rows=[events[i] for i in idx]
    page=np.array([r['page'] for r in rows])
    j=np.arange(len(idx))
    offset=j-np.maximum.accumulate(np.where(np.r_[True,page[:-1]!=page[1:]],j,0))
    phases=[offset%p for p in range(2,17)]
    denom=[np.bincount(v) for v in phases]
    masks={'top_quarter':[], 'bottom_quarter':[], 'first_word':[], 'last_word':[], 'paragraph_start_line':[]}
    for r in rows:
        for v,m in zip(masks.values(),[(r['line']-.5)/r['lines']<.25,(r['line']-.5)/r['lines']>=.75,
                       r['word_index']==1,r['word_index']==r['words'],r['start']]):
            v.append(bool(m))
    masks={k:np.flatnonzero(v) for k,v in masks.items()}
    lag=[np.flatnonzero(offset>=d) for d in range(1,17)]
    def test(bits):
        x=bits[idx]
        out={k:x[v].mean() for k,v in masks.items()}
        out['zlib_bytes']=len(zlib.compress(np.packbits(x).tobytes(),9))
        for d,v in enumerate(lag,1):
            out['equal_'+str(d)]=(x[v]==x[v-d]).mean()
        for p,(v,n) in enumerate(zip(phases,denom),2):
            out['period_'+str(p)]=np.sum((np.bincount(v,weights=x)-n*x.mean())**2/n)
        window=np.zeros(len(x),dtype=np.int32)
        for k in range(1,17):
            window[1:]=window[:-1]*2+x[1:]
            window[0]=x[0]
            if k in (4,8,12,16):
                c=np.bincount(window[offset>=k-1])
                out['repeat_'+str(k)]=int(c@(c-1)//2)
                if strict:
                    m=c[1:(1<<k)-1]
                    out['mixed_'+str(k)]=int(m@(m-1)//2)
        return out
    return idx,offset,test

def run(book,trials=999,strict=False):
    events,groups=extract(book)
    bits=np.array([r['bit'] for r in events],dtype=np.uint8)
    tag='-strict' if strict else ''
    if strict:
        split=defaultdict(list)
        for key,rows in groups.items():
            for ix in rows:split[key,events[ix[0]]['start']].append(ix)
        groups=split
    batches=defaultdict(list)
    for v in groups.values():
        if len(v)>1 and np.any(bits[np.array(v)]!=bits[list(v[0])]):batches[len(v[0])].append(v)
    perm=[]
    for blocks in batches.values():
        a=np.concatenate(blocks)
        g=np.repeat(np.arange(len(blocks)),list(map(len,blocks)))
        perm.append((a,g))
    movable=np.zeros(len(bits),bool)
    for blocks in batches.values():
        for v in blocks:movable[np.array(v)]=np.ptp(bits[np.array(v)],axis=0)>0
    streams={f:stream(events,f,strict) for f in ('all','K','C','G')}
    summary=[]
    pagebits=defaultdict(dict)
    for f,(idx,offset,_) in streams.items():
        summary.append(dict(stream=f,N=len(idx),ones=int(bits[idx].sum()),movable=int(movable[idx].sum())))
        for i in idx:
            p=events[i]['page']
            pagebits[p][f]=pagebits[p].get(f,'')+str(bits[i])
    write(D/f'{book}-streams.tsv',[dict(page=p,**{f:s.get(f,'') for f in streams}) for p,s in pagebits.items()])
    write(D/f'{book}{tag}-bit-counts.tsv',summary)
    print(book,summary,flush=True)
    rng=np.random.default_rng(42)
    values=[]
    for t in range(trials+1):
        x=bits.copy()
        if t:
            for a,g in perm:x[a]=bits[a[np.argsort(g+rng.random(len(g)))]]
        tests={(f,k):v for f,(_,_,fn) in streams.items() for k,v in fn(x).items()}
        values.append(list(tests.values()))
    v=np.array(values)
    sd=v.std(0)
    z=np.abs(v-v.mean(0))/np.where(sd>1e-10,sd,np.inf)
    mx=z.max(1)
    results=[]
    for i,(f,name) in enumerate(tests):
        results.append(dict(stream=f,test=name,actual=v[0,i],mean=v[1:,i].mean(),sd=sd[i],
                         p=np.mean(z[:,i]>=z[0,i]),adjusted=np.mean(mx>=z[0,i])))
    results.sort(key=lambda r:r['adjusted'])
    write(D/f'{book}{tag}-bit-tests.tsv',results)
    print(book,[(r['stream'],r['test'],r['adjusted']) for r in results[:6]],flush=True)

if __name__=='__main__':
    for strict in (False,True):
        for b in FILES:run(b,strict=strict)
