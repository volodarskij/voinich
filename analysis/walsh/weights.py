from halves import *
out=[];weights=[]
for book in ('ZL','IT'):
    lines={r.name:r for r in read(book) if r.kind in ('P0','P1')}
    pairs=make(book)['line']
    qs=np.array([r[0] for r in pairs])
    X=np.array([[list(map(vec,split(lines[r[i]].words))) for i in (2,3)] for r in pairs])
    a,b=(X[:,0]-X[:,1]).transpose(1,0,2)
    d=a+b
    strict=np.array([all(not lines[r[i]].end and not lines[r[i]].start and all(c=='.' for c in lines[r[i]].cuts) for i in (2,3)) for r in pairs])
    def score(w):return .5-.5*np.sign((a*w).sum(1)*(b*w).sum(1))
    for penalty in (.1,1,10):
        W=np.ones_like(d)
        for f in range(4):
            test=np.array([fold(q)==f for q in qs])
            h=d[~test].T@d[~test]/sum(~test)
            w=np.linalg.solve(h+penalty*np.eye(len(abc)),np.ones(len(abc)))
            w/=w.mean()
            W[test]=w
            weights.append([book,penalty,f,*np.round(w,4)])
        for label,t in [('all',np.ones(len(qs),bool)),('interior',strict)]:
            delta=score(W)-score(1)
            g=np.array([[delta[t&(qs==q)].sum(),sum(t&(qs==q))] for q in sorted(set(qs[t]))])
            boot=g[np.random.default_rng(66).integers(len(g),size=(10000,len(g)))].sum(1)
            out.append([book,penalty,label,sum(t),*np.round([score(1)[t].mean(),score(W)[t].mean(),delta[t].mean(),*np.quantile(boot[:,0]/boot[:,1],[.025,.975])],5)])
save('weights','book ridge fold '+' '.join(abc),weights)
save('weighted','book ridge sample n base fitted gain low high',out)
