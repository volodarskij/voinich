from run import *
def rank(v):
    piv={}
    for x in v:
        while x:
            j=x.bit_length()
            if j not in piv:
                piv[j]=x;break
            x^=piv[j]
    return len(piv)
def vec(t):
    c=Counter(t)
    return np.array([c[a] for a in abc],float)
def split(w):
    i=len(w)//2
    return [''.join(w[:i]),''.join(w[i:])]
ranks=[];scores=[];folds=[]
for book in ('ZL','IT'):
    lines={r.name:r.words for r in read(book) if r.kind in ('P0','P1') and all(r.words) and len(r.words)>=4 and r.lang in ('A','B')}
    halves=[list(map(encode,split(w))) for w in lines.values()]
    ranks.append([book,len(lines),rank([(x^y)|(1<<19) for x,y in halves]),rank([x|(y<<19)|(1<<38) for x,y in halves])])
    pairs=make(book)['line']
    qs=np.array([r[0] for r in pairs])
    X=np.array([[list(map(vec,split(lines[r[i]]))) for i in (2,3)] for r in pairs])
    for method in ('length','raw','composition','adjusted'):
        z=X.copy()
        if method=='length':z=z.sum(-1,keepdims=True)
        if method=='composition':z/=z.sum(-1,keepdims=True)
        v=z[:,0]-z[:,1]
        a,b=v[:,0],v[:,1]
        pred=np.zeros(len(qs))
        for f in range(4):
            test=np.array([fold(q)==f for q in qs]);tr=~test
            def prepare(c):
                if method=='adjusted':
                    length=c.sum(1)
                    c=c-np.outer(length,length[tr]@c[tr]/(length[tr]@length[tr]))
                return c/np.maximum(np.sqrt((c[tr]**2).mean(0)),.25)
            x,y=map(prepare,(a,b))
            mat=x[tr].T@y[tr]/tr.sum()
            pred[test]=np.sum((x[test]@mat)*y[test],axis=1)
            folds.append([book,method,f,int(test.sum()),round(np.mean(.5+.5*np.sign(pred[test])),5)])
        acc=.5+.5*np.sign(pred)
        g=np.array([[acc[qs==q].sum(),sum(qs==q)] for q in sorted(set(qs))])
        boot=g[np.random.default_rng(64).integers(len(g),size=(10000,len(g)))].sum(1)
        scores.append([book,method,len(acc),*np.round([acc.mean(),*np.quantile(boot[:,0]/boot[:,1],[.025,.975])],5)])
save('rank','book lines whole20 halves39',ranks)
save('matching','book model pairs accuracy low high',scores)
save('matching_folds','book model fold pairs accuracy',folds)
