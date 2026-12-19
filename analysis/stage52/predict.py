from records import *
out=table('entropy.tsv','book order N plugin heldout')
res=table('metadata.tsv','book field N heldout gain lo hi coverage')
rng=np.random.default_rng(522)
fields=['line','paragraph','par_line','hand','side','panel','quire','language','illustration','kind','start','end','spread','position','hand_position','hand_language']
def key(d,k):
    if k=='position':return (d['line'],d['paragraph'],d['par_line'],d['start'],d['end'])
    if k=='hand_position':return (d['hand'],d['start'],d['end'],min(d['par_line'],4))
    if k=='hand_language':return d['hand'],d['language']
    return d[k]
def pack(book):
    meta={r.name:d for r,d,t,s in records(book)}
    seq,_=corpus(book)
    ctx=[];targets=[];units=[];rows=[]
    for r,w in seq:
        d=meta[r.name]
        # Both sides of the same leaf always stay together.
        f=d['folio'] or 85
        s=' '.join(w)
        x=0
        for c in s:
            ctx.append(x);targets.append(abc.index(c));units.append(f);rows.append(d)
            x=(x*22+abc.index(c)+1)%22**6
    return np.array(ctx),np.array(targets),np.array(units),rows
def local(a,b):
    # Counts of context and context+target, using only training examples.
    u,c=np.unique(a,return_counts=True)
    loc=np.searchsorted(u,b)
    return np.where(u[np.minimum(loc,len(u)-1)]==b,c[np.minimum(loc,len(u)-1)],0)
def empirical(a):
    n=np.unique(a,return_counts=True)[1]
    return np.log2(len(a))-np.sum(n*np.log2(n))/len(a)
tx,ty,tf,tr=pack('ZL')
train=tf%3!=0
for book in ['ZL','IT']:
    x,y,f,rows=pack(book)
    test=f%3==0
    prob=1/20
    for order in range(7):
        a=tx[train]%22**order
        b=x[test]%22**order
        n=local(a,b)
        joint=local(a*22+ty[train],b*22+y[test])
        alpha=10 if not order else 24
        prob=(joint+alpha*prob)/(n+alpha)
        allctx=x%22**order
        h=empirical(allctx*22+y)-empirical(allctx)
        out.writerow([book,order,len(b),h,-np.log2(prob).mean()])
        if order==3:baseline=prob.copy()
    ids,inv=np.unique(f[test],return_inverse=True)
    boot=rng.integers(len(ids),size=(5000,len(ids)))
    for field in fields:
        codes={}
        def code(d):
            v=key(d,field)
            return codes.setdefault(v,len(codes))
        a=np.array([code(r) for r in tr])[train]*22**3+tx[train]%22**3
        b=np.array([code(r) for r in rows])[test]*22**3+x[test]%22**3
        n=local(a,b)
        joint=local(a*22+ty[train],b*22+y[test])
        if field=='spread':
            # Missing spread is not an identifier.
            ok=np.array([r['spread']>0 for r in rows])[test]
            n=n*ok;joint=joint*ok
        q=(joint+32*baseline)/(n+32)
        gain=np.log2(q/baseline)
        bs=np.bincount(inv,weights=gain)[boot].sum(1)/np.bincount(inv)[boot].sum(1)
        res.writerow([book,field,len(b),-np.log2(q).mean(),gain.mean(),*np.percentile(bs,[2.5,97.5]),(n>0).mean()])
