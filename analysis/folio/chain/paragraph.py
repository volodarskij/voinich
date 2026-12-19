"""Align complete P0 paragraphs; paired contrasts and interior order tests."""
from line_seed import *

def paragraphs(book):
    a=[]
    for r in read(book):
        if r.kind!='P0':continue
        if r.start:a=[r]
        elif a and a[-1].p==r.p:a.append(r)
        else:a=[]
        if r.end and a:
            yield a
            a=[]

def sequence(r):
    s={f:'' for f in families}
    if r.words[0]:
        for w in r.words[1:]:
            if not w:continue
            key,bits=encode(w)
            for f,z in zip((u for u in key if u in families),bits):s[f]+=str(z)
    return s

def mean(s):return s.count('1')/len(s) if s else None

def paired(data,rng):
    # Resample pages, preserving all paragraphs on each selected page.
    pages=defaultdict(list)
    for p,x,y in data:pages[p].append(y-x)
    if not pages:return {}
    t=np.array([(sum(v),len(v)) for v in pages.values()])
    reps=rng.multinomial(len(t),np.full(len(t),1/len(t)),size=4999)@t
    lo,hi=np.quantile(reps[:,0]/reps[:,1],[.025,.975])
    return dict(N=len(data),pages=len(t),before=np.mean([x for _,x,y in data]),after=np.mean([y for _,x,y in data]),
                change=t[:,0].sum()/len(data),low=lo,high=hi,up=sum(y>x for _,x,y in data),down=sum(y<x for _,x,y in data))

def order(series,rng):
    # Exclude both endpoints and keep missing line positions fixed.
    idx=[];pos=[];rev=[];val=[];edges=defaultdict(list)
    for s in series:
        if len(s)<5:continue
        cells={i:mean(s[i]) for i in range(1,len(s)-1) if s[i]}
        if len(cells)<2:continue
        center=np.mean(list(cells.values()))
        loc={}
        for i,v in cells.items():
            loc[i]=len(val)
            pos.append(i);rev.append(len(s)-1-i);val.append(v-center)
            for d in range(1,9):
                if i-d in loc:edges[d].append((loc[i-d],loc[i]))
        idx.append(len(cells))
    group=np.repeat(np.arange(len(idx)),idx)
    v=np.array(val)
    tests={}
    # Precompute a sine and cosine for each period, counted from either end.
    basis=[]
    for name,p in [('start',pos),('end',rev)]:
        for period in range(2,9):
            angle=2*np.pi*np.array(p)/period
            basis.extend([np.cos(angle),np.sin(angle)])
            tests[name+str(period)]=len(v)
    for d,e in edges.items():tests['lag'+str(d)]=len(e)
    mat=np.array(basis).T
    values=[]
    for batch in range(20):
        x=v[np.argsort(group+rng.random((100,len(group))),axis=1)]
        if batch==0:x[0]=v
        spec=np.square(x@mat).reshape(len(x),-1,2).sum(2)/len(v)
        lags=[]
        for e in edges.values():
            i,j=np.array(e).T
            lags.append(np.mean(x[:,i]*x[:,j],axis=1))
        values.append(np.column_stack([spec,*lags]))
    return tests,np.vstack(values)

def run(book):
    data=list(paragraphs(book))
    rows=[];sums=[];profiles=[];edges=[];stats=[];matrices=[]
    rng=np.random.default_rng(42)
    series=defaultdict(list)
    for a in data:
        seq=[sequence(r) for r in a]
        for j,r in enumerate(a):
            rows.append(dict(paragraph=a[0].name,line=r.name,length=len(a),start=j+1,end=len(a)-j,**seq[j]))
        for f in families:
            s=[v[f] for v in seq]
            series[f].append(s)
            for j in range(len(s)-1):
                if s[j] and s[j+1]:
                    edges.append(dict(stream=f,paragraph=a[0].name,length=len(a),start=j+1,end=len(a)-j,
                        line=a[j].name,next_line=a[j+1].name,before=mean(s[j]),after=mean(s[j+1]),change=mean(s[j+1])-mean(s[j])))
    for f,sets in series.items():
        for size in [0,-1]+sorted(set(map(len,sets))):
            selected=[s for s in sets if size==0 or (size==-1 and len(s)>=9) or len(s)==size]
            for direction in ('start','end'):
                for j in range(max(map(len,selected))):
                    cells=[s[j if direction=='start' else -j-1] for s in selected if len(s)>j]
                    vals=[mean(s) for s in cells if s]
                    profiles.append(dict(stream=f,length={0:'all',-1:'9+'}.get(size,size),direction=direction,
                        index=j+1,eligible=len(cells),observed=len(vals),bits=sum(map(len,cells)),
                        pooled=mean(''.join(cells)),average=np.mean(vals) if vals else ''))
        groups=defaultdict(list)
        for a,s in zip(data,sets):
            n=len(s)
            def add(name,x,y):
                if x and y:groups[name].append((a[0].p,mean(x),mean(y)))
            if n>=3:
                add('first_to_second',s[0],s[1])
                add('penultimate_to_last',s[-2],s[-1])
            if n>=9:
                early=''.join(s[1:4]);late=''.join(s[6:9])
                add('long_early_to_late',early,late)
                add('long_second_to_ninth',s[1],s[8])
                add('long_early_to_pre_end',early,''.join(s[-4:-1]))
                if s[0] and early and late:
                    add('triple_first_to_early',s[0],early)
                    add('triple_early_to_late',early,late)
                    add('triple_first_to_late',s[0],late)
                if n>=10:add('long_no_end',early,late)
        for name,items in groups.items():sums.append(dict(stream=f,test=name,**paired(items,rng)))
        labels,v=order(sets,rng)
        matrices.append(v)
        stats.extend(dict(stream=f,test=k,N=n) for k,n in labels.items())
    v=np.column_stack(matrices)
    z=np.abs(v-v.mean(0))/np.maximum(v.std(0),1e-12)
    for i,r in enumerate(stats):
        r.update(actual=v[0,i],null=v[1:,i].mean(),adjusted=np.mean(z.max(1)>=z[0,i]))
    for suffix,t in [('lines',rows),('profile',profiles),('paired',sums),('edges',edges),('cycles',stats)]:
        write(D/f'{book}-para-{suffix}.tsv',t)
    print(book,len(data),len(rows),min(r['adjusted'] for r in stats))

if __name__=='__main__':
    for b in FILES:run(b)
