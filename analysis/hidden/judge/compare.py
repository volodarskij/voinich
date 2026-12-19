import numpy as np
from features import data
import sys
def measures(W,wn,E,en):
    for a,n,g in [(W,wn,'w'),(E,en,'e')]:
        s=np.cumsum(a,2)
        yield g+' avg',n,s[:,:,-1]/a.shape[2]
        yield g+' stdev',n,a.std(2)
        for i in [20,50,100,150,200,300,600]:
            if i>=a.shape[2]:continue
            yield g+' first'+str(i),n,s[:,:,i-1]/i
            yield g+' diff'+str(i),n,s[:,:,i-1]/i-(s[:,:,-1]-s[:,:,i-1])/(a.shape[2]-i)
        if g=='w':
            for i in range(10):
                yield g+' col'+str(i),n,a[:,:,i::10].mean(2)
            for i in range(5):yield g+' row'+str(i),n,a.reshape(*a.shape[:2],6,5,10)[:,:,:,i,:].mean((2,3))
        if g=='w':
            subset=np.array([i for i,k in enumerate(n) if k in ['nkt','ncs','noaeiy','noyq','fkt','foyq','fo','fq','fy','fc','fs','ey','er','en','el','ok'] or len(k)>3])
            a=a[:,subset]
            n=[n[i] for i in subset]
        for k in [2,3,4,5,6,7,8,10,16]:
            yield g+' period'+str(k),n,a[:,:,:a.shape[2]//k*k].reshape(*a.shape[:2],-1,k).mean(2).std(2)
        b=a-a.mean(2,keepdims=True)
        for k in [1,2,3,4,5,6,7,8,10,15,16,20,25,30,50]:
            yield g+' ac'+str(k),n,(b[:,:,:-k]*b[:,:,k:]).mean(2)
def standardize(X,lang,onset):
    Z=np.zeros_like(X)
    for l in ['A','B']:
        ind=lang==l
        ref=ind&(np.arange(len(lang))>=onset)
        m=X[ref].mean(0)
        s=X[ref].std(0)
        Z[ind]=(X[ind]-m)/np.where(s>1.e-6,s,np.inf)
    return Z
def report(public=False):
    a,b,c,d,lang=data(public)
    onset=416
    if not public:
        # Toy assay: bias parity and a binary choice by phase up to variable lengths on 80 disjoint pages
        rng=np.random.default_rng(128)
        a[:80,b.index('odd'),:125]=rng.random((80,125))<(np.arange(125)%5*.15+.12)
        c[80:160,d.index('head'),:250]=rng.random((80,250))<.5
    x=[]; fn=[]
    for group,names,v in measures(a,b,c,d):
        x.append(v)
        fn.extend([group+' '+k for k in names])
    X=np.concatenate(x,1)
    Z=standardize(X,lang,onset)
    print('X',X.shape)
    print('lang',[(lang[j:k]=='A').mean() for j,k in [(0,320),(320,416)]])
    for typ,qq in [('mean',np.clip(Z,-5,5)),('abs',np.minimum(abs(Z),5)),('max',abs(Z)),('out',abs(Z)>2.6)]:
        T=qq[:320]; N=qq[onset:]
        v=np.sqrt(T.var(0)/320+N.var(0)/len(N))
        t=(T.mean(0)-N.mean(0))/np.maximum(v,.003)
        if typ=='max':t=T.max(0)-N.max(0)
        ind=np.argsort(-abs(t) if typ!='max' else -t)
        print(typ)
        for i in ind[:22]:
            print(f'{fn[i]:23}',*(f'{k:6.2f}' for k in [t[i],T[:160,i].mean(),T[160:,i].mean(),qq[320:416,i].mean(),N[:,i].mean(),T[:,i].max(),N[:,i].max()]))
    np.savez('summary.npz',Z=Z,X=X,fn=fn,lang=lang)
if __name__=='__main__':report('public' in sys.argv)
