from lex import *
def run(ed,join=False):
    rows=[r for r in read(ed,join=join) if r.kind=='P0']
    gap={r.p for r in rows if '<->' in r.cuts}
    words=defaultdict(list);counts=defaultdict(Counter)
    for r in rows:
        stop=len(r.words)
        for j in reversed(range(len(r.words))):
            if j<len(r.cuts) and r.cuts[j]=='<->':stop=j+1
            if not j or r.cuts[j-1]=='<->':continue
            u=r.words[j]
            if not u:continue
            d=stop-j-1
            pos='mid' if d>=2 else ('pre' if d else '')+('gap' if stop<len(r.words) else 'end' if r.end else 'line')
            words[r.p,u].append((r.q,r.name,pos))
            counts[r.p in gap,pos][u.endswith('m')]+=1
    out=[]
    for (p,w),occ in words.items():
        for v,x in sorted(set((w[:k]+w[k+1:],x) for k,x in enumerate(w) if x in 'ei')):
            for q,l,a in occ:
                for _,m,b in words.get((p,v),[]):
                    if l==m or (a=='mid')==(b=='mid'):continue
                    out.append(dict(q=q,p=p,gaps=int(p in gap),long=w,short=v,x=x,long_at=l,short_at=m,position=b if a=='mid' else a,long_edge=int(a!='mid')))
    write(D/(ed+('_join' if join else '')+'_gap.tsv'),out)
    print(ed,join,'gap pages',len(gap))
    rng=np.random.default_rng(42)
    for g,pos in sorted(counts):
        C=counts[g,pos];z=defaultdict(list)
        for r in out:
            if r['gaps']==g and r['position']==pos:z[r['q']].append(r['long_edge'])
        print(int(g),pos,'m',C[True],sum(C.values()),end=' ')
        if z:
            a=np.array([[sum(v),len(v)]for v in z.values()])
            sims=a[rng.integers(len(a),size=(10000,len(a)))].sum(1)
            print('long',*a.sum(0),'q',len(a),np.round([a[:,0].sum()/a[:,1].sum(),*np.quantile(sims[:,0]/sims[:,1],[.025,.975])],3))
        else:print()
for ed,j in [('ZL',False),('IT',False),('ZL',True)]:run(ed,j)
