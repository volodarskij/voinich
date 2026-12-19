from info import *
rng=np.random.default_rng(520)
out=table('mutual.tsv','book unit lag pairs MI null difference p_upper')
def entropy(a):
    s=np.sort(a)
    c=np.diff(np.r_[0,np.flatnonzero(s[1:]!=s[:-1])+1,len(s)])
    return np.log2(len(s))-np.sum(c*np.log2(c))/len(s)
def mi(a,b,m):return entropy(a)+entropy(b)-entropy(a*m+b)
for book in ['ZL','IT']:
    seq,runs=corpus(book)
    for unit,groups in [('symbol',[' '.join(w) for r,w in seq]),('word',[w for r,w in seq]),('line',[[r.s[:2] if hasattr(r,'s') else ' '.join(r.words)[:2] for r in g] for g in runs])]:
        lengths=list(map(len,groups))
        group=np.repeat(np.arange(len(groups)),lengths)
        x=np.unique([s for g in groups for s in g],return_inverse=True)[1]
        m=x.max()+1
        for k in [1,2,4,8]:
            keep=np.flatnonzero(group[:-k]==group[k:])
            if not len(keep):continue
            val=mi(x[keep],x[keep+k],m)
            sims=[]
            for _ in range(99):
                z=x[np.argsort(group+rng.random(len(x)))]
                sims.append(mi(z[keep],z[keep+k],m))
            row=[book,unit,k,len(keep),val,np.mean(sims),val-np.mean(sims),(1+sum(np.array(sims)>=val-1e-10))/100]
            print(*row);out.writerow(row)
