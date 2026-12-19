"""Family of textual predictors for testing the unchanged corpus."""
import collections as co
import numpy as np

def kernels(text):
    def gram(X):
        X=X-X.mean(axis=0)
        K=X@X.T
        return K/np.diag(K).mean()
    def lexical(rows):
        freq=co.Counter(w for row in rows for w in set(row))
        voc={w:j for j,(w,n) in enumerate((w,n) for w,n in freq.items() if n>=2)}
        X=np.zeros((len(rows),len(voc)))
        for j,row in enumerate(rows):
            for w,n in co.Counter(row).items():
                if w in voc:
                    X[j,voc[w]]=np.sqrt(n)*np.log(1+len(rows)/freq[w])
        return gram(X/np.maximum(np.linalg.norm(X,axis=1,keepdims=True),1e-10))
    def scalar(X):
        X=np.array(X,float)
        return gram(X/(X.std(axis=0)+1e-8))
    def ngrams(s,n):
        return [s[i:i+n] for i in range(len(s)-n+1)]
    lines=[[s.split() for s in t.split('|')] for t in text]
    words=[[w for s in doc for w in s] for doc in lines]
    for rows in [words,[[s[0] for s in doc if s] for doc in lines],
                 [[s[-1] for s in doc if s] for doc in lines]]:
        yield lexical(rows)
    for n in (1,2,3,4):
        yield lexical([ngrams(' '.join(d),n) for d in words])
    yield scalar([[len(d),len(ls),len(d)/len(ls),np.std(list(map(len,ls))),
                   len(set(d))/len(d),len(set(d)),np.mean(list(map(len,d))),
                   np.std(list(map(len,d))),d.count('?')/len(d),
                   max(co.Counter(d).values())/len(d)]
                   for d,ls in zip(words,lines)])
    yield scalar([[len(d)] for d in words])

def predictors(text,groups):
    K=list(kernels(text))
    K.append(np.mean(K,axis=0))
    n=len(text)
    for k in K:
        # Linear map from labels to out-of-group scores for ridge and centroid.
        for reg in (1.,100.):
            p=np.zeros_like(k)
            for g in np.unique(groups):
                train,test=np.flatnonzero(groups!=g),np.flatnonzero(groups==g)
                c=np.eye(len(train))-1/len(train)
                A=c@k[np.ix_(train,train)]@c + reg*np.eye(len(train))
                Q=(k[np.ix_(test,train)]-k[np.ix_(train,train)].mean(axis=0))@c
                p[np.ix_(test,train)]=np.linalg.solve(A,Q.T).T
            yield p

def auc(y,s):
    d=s[y==1]-s[y==0,None]
    return np.mean((d>0)+.5*(d==0))

def test_models(text,groups,Y,draws=1999):
    # Compare max validation score against label randomizations, retaining group totals
    # or global totals. Ties in continuous scores are broken deterministically.
    rng=np.random.default_rng(42)
    P=list(predictors(text,groups))
    for mode in ('global','within'):
        A=[]
        for y in Y:
            L=np.repeat(y[:,None],draws+1,axis=1)
            for g in (np.unique(groups) if mode=='within' else [None]):
                ix=np.ones(len(y),bool) if g is None else groups==g
                L[ix,1:]=rng.permuted(L[ix,1:],axis=0)
            A.append(L)
        L=np.hstack(A)
        n=L.sum(axis=0)
        vals=[]
        for p in P:
            S=p@L
            ordered=np.take_along_axis(L,np.argsort(S,axis=0),axis=0)
            vals.append((ordered*np.cumsum(1-ordered,axis=0)).sum(axis=0)/(n*(len(L)-n)))
        vals=np.array(vals).reshape(len(P),len(Y),draws+1)
        M=vals.max(axis=0)
        yield mode,vals[:,:,0].T,(M>=M[:,0,None]).mean(axis=1)
