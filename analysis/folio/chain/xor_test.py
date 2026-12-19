"""Reversible XOR streams and held-quire sequential prediction."""
from bits import D,FILES,read,write,np,defaultdict
from source import load

def boundaries(v):
    return np.r_[True,v[1:]!=v[:-1]]

def plan(book,events):
    para={}
    n=0
    prev=None
    for r in read(book):
        if r.kind!='P0':continue
        if r.start or prev!=r.p:n+=1
        para[r.name]=n
        prev=None if r.end else r.p
    result=[]
    export=[]
    for f in ('all','K','C','G'):
        idx=np.array([i for i,r in enumerate(events) if f=='all' or r['family']==f])
        rows=[events[i] for i in idx]
        def col(k):return np.array([r[k] for r in rows])
        q=np.unique(col('quire'),return_inverse=True)[1]
        typ=np.unique([r['lang']+r['family'] for r in rows],return_inverse=True)[1]
        word=col('loc')
        line=np.array([w.split('.w')[0] for w in word])
        page=col('page')
        x=col('bit').astype(int)
        limits=dict(word=word,line=line,paragraph=np.array([para[l] for l in line]),page=page,continuous=np.zeros(len(q)))
        start=np.flatnonzero(boundaries(page))
        outputs=[]
        for name,ids in limits.items():
            reset=boundaries(ids)
            y=x^(np.roll(x,1)*(~reset))
            decoded=np.bitwise_xor.accumulate(y)
            decoded^=np.repeat(np.r_[0,decoded[np.flatnonzero(reset)[1:]-1]],np.diff(np.r_[np.flatnonzero(reset),len(x)]))
            assert np.array_equal(decoded,x)
            outputs.append(y)
            # Cross-validation never uses a previous bit from a different quire.
            cv=reset|boundaries(q)
            ctx=np.unique(typ*2+cv,return_inverse=True)[1]
            result.append((f,name,idx,q,cv,ctx))
        for i,j in zip(start,np.r_[start[1:],len(q)]):
            export.append(dict(stream=f,folio=page[i],**{k:''.join(map(str,y[i:j])) for k,y in zip(limits,outputs)}))
    write(D/f'{book}-xor-streams.tsv',export)
    return result

def losses(q,ctx,target):
    # Jeffreys prior for each binary prediction context.
    h=np.bincount((ctx*2+target)*16+q,minlength=(int(ctx.max())+1)*32).reshape(-1,2,16)
    tr=h.sum(2,keepdims=True)-h+.5
    return (h*np.log2(tr.sum(1,keepdims=True)/tr)).sum((0,1))

def score(x,q,reset,ctx,full):
    back=np.roll(x,1)*(~reset)
    y=x^back
    prev=np.roll(y,1)*(~reset)
    out=dict(raw=losses(q,ctx,x),raw1=losses(q,2*ctx+back,x),xor1=losses(q,2*ctx+prev,y))
    if full:
        out['xor0']=losses(q,ctx,y)
        out['both']=losses(q,4*ctx+2*back+prev,x)
        assert np.allclose(out['both'],losses(q,4*ctx+2*back+prev,y))
    return out

def shuffle_plan(events):
    groups=defaultdict(list)
    for i,r in enumerate(events):
        if r['slot']=='1':groups[r['page'],r['form'],r['start']].append(tuple(range(i,i+sum(c in 'KCG' for c in r['form']))))
    bysize=defaultdict(list)
    for v in groups.values():
        if len(v)>1:bysize[len(v[0])].append(v)
    return [(np.concatenate(v),np.repeat(np.arange(len(v)),list(map(len,v)))) for v in bysize.values()]

def run(book,trials=999):
    events=load(D/f'{book}-bits.tsv')
    x=np.array([int(r['bit']) for r in events])
    plans=plan(book,events)
    perms=shuffle_plan(events)
    rng=np.random.default_rng(42)
    out=[]
    folds=[]
    values=[]
    labels=sorted({r['quire'] for r in events})
    for t in range(trials+1):
        a=x.copy()
        if t:
            for ids,g in perms:a[ids]=x[ids[np.argsort(g+rng.random(len(g)))]]
        tests=[]
        for f,name,idx,q,reset,ctx in plans:
            s=score(a[idx],q,reset,ctx,t==0)
            n=len(idx)
            tests.append((s['raw1'].sum()-s['xor1'].sum())/n)
            if not t:
                out.append(dict(stream=f,reset=name,N=n,starts=int(reset.sum()),**{k:v.sum()/n for k,v in s.items()},
                        xor_wins=int((s['raw1']>s['xor1']+1e-10).sum())))
                for j,label in enumerate(labels):
                    if (q==j).any():
                        folds.append(dict(stream=f,reset=name,quire=label,N=int((q==j).sum()),**{k:v[j] for k,v in s.items()}))
        values.append(tests)
    v=np.array(values)
    z=np.abs(v-v.mean(0))/np.maximum(v.std(0),1e-12)
    for j,r in enumerate(out):
        r.update(gain=v[0,j],null=v[1:,j].mean(),adjusted=np.mean(z.max(1)>=z[0,j]))
    write(D/f'{book}-xor.tsv',out)
    write(D/f'{book}-xor-folds.tsv',folds)
    print(book,'done',flush=True)

if __name__=='__main__':
    for b in FILES:run(b)
