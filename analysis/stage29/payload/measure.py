import numpy as np
from data import *
from functools import lru_cache
import csv,sys,ctypes,subprocess
from array import array
import time
@lru_cache(None)
def shapes(x):
    return (x[0],x[-1],x[:2],x[-2:],x[1:2],x[-2:-1],x[:3],x[-3:],x)
@lru_cache(100000)
def edge(x,y):
    X,Y=shapes(x),shapes(y)
    a,b=min(9,len(x)),min(9,len(y))
    z=[(0,('len',a,b),.135),(0,('prod',),.024*(a-5)*(b-5))]
    for i,u in enumerate(X):
        for j,v in enumerate(Y):
            if i==8 or j==8:
                family=2 if i==j else 3
                factor=.28 if i==j else (.123 if min(i,j)<2 else .094)
            elif max(i,j)>=2:
                family=1
                factor=.073 if min(i,j)<2 else .052
            else:
                family,factor=0,.15
            z.append((family,(i,j,u,v),factor))
    for k in range(2):
        z.extend([(0,('xl',k,X[k],b),.11),(0,('ly',k,a,Y[k]),.11)])
    for k in range(1,5):
        for l,same in enumerate([x[:k]==y[:k],x[-k:]==y[-k:],x[-k:]==y[:k]]):
            if same and min(a,b)>=k: z.append((0,('same',k,l),.195))
    for k in [1,2,3]:
        m=set(x[i:i+k] for i in range(len(x)-k+1))
        n=set(y[i:i+k] for i in range(len(y)-k+1))
        z.append((0,('common',k),.16*len(m&n)))
    return z
def slot(x,i,n):
    l=min(9,len(x))
    for j,p in enumerate((int(3*i/n), min(i,3), min(n-1-i,3))):
        for k,u in enumerate(shapes(x)[:-1]):
            yield 0,('pos',j,p,k,u),.112 if k<2 else .061
        yield 0,('poslen',j,p,l),.19
        yield 0,('poslinear',j,p),.083*(l-5)
def diff(w,i,j):
    z=[Counter() for k in range(4)]
    for s in [1,-1]:
        for a in {i-1,j-1,i,j}:
            for k,l,v in edge(w[a],w[a+1]): z[k][l]+=s*v
        for a in [i,j]:
            for k,l,v in slot(w[a],a,len(w)): z[k][l]+=s*v
        w[i],w[j]=w[j],w[i]
    return z
def matrix(db):
    catalog=[{} for _ in range(4)]
    idx=[array('i') for _ in range(4)]; val=[array('f') for _ in range(4)]; ptr=[[0] for _ in range(4)]
    meta=[]
    for q,l,key,w in records('ZL' if db=='NULL' else db):
        if db=='NULL':
            rng=rand('NULL'+key)
            classes={}
            c=Counter(w)
            for i in range(1,len(w)-1):
                a=w[i]
                if c[a]==1 and '*' not in w[i-1:i+2]:
                    classes.setdefault((a[0],a[-1]),[]).append(i)
            for pos in classes.values():
                v=[w[i] for i in pos]
                rng.shuffle(v)
                for i,a in zip(pos,v): w[i]=a
        p,e,s=pairs(w)
        if not p:continue
        rng=rand(key)
        t=rng.choice(e) if e else None
        u=rng.choice(s) if s else None
        train=rng.sample(p,min(3,len(p)))+[x for x in (t,u) if x]
        for i,j in sorted(set(train)):
            meta.append([q,l,key,' '.join(w),i,j,int((i,j)==t),int((i,j)==u)])
            for k,d in enumerate(diff(w,i,j)):
                cat=catalog[k]
                for f,v in d.items():
                    if abs(v)>1e-7:
                        idx[k].append(cat.setdefault(f,len(cat)))
                        val[k].append(v)
                ptr[k].append(len(idx[k]))
    print('matrix',len(meta),[len(c) for c in catalog],flush=True)
    edge.cache_clear();shapes.cache_clear()
    return meta,[np.array(p,dtype='i') for p in ptr],[np.array(a,dtype='i') for a in idx],[np.array(x,dtype='f') for x in val]
def predict(features,M,lib,epochs=12):
    meta,ptr,idx,val=M
    n=len(meta)
    group=np.unique([r[0] for r in meta],return_inverse=True)[1].astype('i')
    merged=sum(ptr[k] for k in features)
    offset=np.zeros(n+1,dtype='i')
    index=np.zeros(merged[-1],dtype='i'); value=np.zeros(len(index),dtype='f')
    dim=0
    for k in features:
        dest=np.repeat((merged+offset-ptr[k])[:-1],np.diff(ptr[k]))+np.arange(ptr[k][-1],dtype='i')
        index[dest]=idx[k]+dim; value[dest]=val[k]; dim+=int(idx[k].max())+1
        offset[:-1]+=np.diff(ptr[k])
    out=np.zeros(n)
    def p(a):return ctypes.c_void_p(a.ctypes.data)
    lib.predict(n,dim,p(merged),p(index),p(value),p(group),int(group.max())+1,epochs,p(out))
    return out
def run(db):
    time0=time.monotonic()
    M=matrix(db); meta=M[0]
    lib=ctypes.CDLL(str(root/'solver.so'))
    scores={}
    for model,feat in [('B',[0]),('F',[0,1,2,3]),('S',[0,1]),('W',[0,2])]:
        s=predict(feat,M,lib)
        if not np.isfinite(s).all():raise Exception()
        scores[model]=s
        for t in [6,7]:
            a=s[[bool(r[t]) for r in meta]]
            print(db,model,t,len(a),round((.5+.5*np.sign(a).mean()),4),round(1-np.logaddexp(0,-a).mean()/np.log(2),5),round(time.monotonic()-time0,1),flush=True)
    with open(root/f'{db}.tsv','w') as f:
        writer=csv.writer(f,delimiter='\t')
        writer.writerow(['q','L','id','words','i','j','edge','equal']+list(scores))
        writer.writerows(r+[s[i] for s in scores.values()] for i,r in enumerate(meta))
if __name__=='__main__':
    for x in sys.argv[1:]:run(x)
