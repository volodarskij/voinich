"""One-prefix prediction. Pooled logistic model, optionally update the intercept causally on each page."""
from binary import *
from dataclasses import replace
from functools import lru_cache

def logistic(x):return 1/(1+np.exp(-np.clip(x,-30,30)))
def fit(X,y,lam):
    beta=np.zeros(X.shape[1])
    for _ in range(25):
        p=logistic(X@beta)
        H=X.T@(X*(p*(1-p))[:,None])+np.diag(lam)
        step=np.linalg.solve(H,X.T@(y-p)-lam*beta)
        beta+=step
        if np.max(abs(step))<1e-8:break
    return beta

def features(t,lag,level):
    a=t.stem
    prev=t.left
    yield ('const','*'),.001
    yield ('init',a[:2]),1.
    yield ('length',min(len(a),7)),4.
    yield ('end',a[-1]),2.
    yield ('stem',a),6.
    yield ('pos',t.key),1.
    if level>=1:yield ('flag',str(t.pred)),.4
    if level>=2:yield ('letter',prev[-1]),1.
    if level>=3:
        yield ('last2',prev[-2:]),5.
        yield ('cross',prev[-1]+'.'+a[:2]),5.
        yield ('onset',onset(prev)),5.
        yield ('repeat',str(prev.endswith(a))),2.
    if level>=4:
        yield ('lag',lag[-1:]),5.
        yield ('pair',lag[-1:]+'.'+prev[-1]),8.
        yield ('previous',prev),12.
def build(X,idx):
    m=np.zeros((len(X),len(idx)))
    for i,feats in enumerate(X):
        for k,r in feats:
            if k in idx:m[i,idx[k]]=1.
    return m
def train(v,lag,level):
    raw=[list(features(t,lag.get(t.where,''),level)) for t in v]
    freq=Counter(k for feats in raw for k,_ in feats)
    reg={k:r for feats in raw for k,r in feats if freq[k]>=3}
    idx={k:i for i,k in enumerate(reg)}
    return idx,fit(build(raw,idx),np.array([t.bit for t in v]),np.array(list(reg.values())))
def score(model,test,lag,level):
    idx,beta=model
    return build([list(features(t,lag.get(t.where,''),level)) for t in test],idx)@beta

def adapt(v,logits):
    """MAP page offset with a unit Gaussian prior, updated only between complete lines."""
    hist=defaultdict(list);out=[]
    for t,z in zip(v,logits):
        w=hist[t.p]
        if w and w[-1][0]>t.line:raise ValueError('reordered lines')
        data=[(a,b) for i,a,b in w if i<t.line]
        w.append((t.line,z,t.bit))
        if not data:
            out.append(z)
            continue
        x,y=np.array(data).T
        c=0.
        for j in range(8):
            p=logistic(x+c)
            delta=((y-p).sum()-c)/(1+(p*(1-p)).sum())
            c+=delta
            if abs(delta)<1e-7:break
        out.append(z+c)
    return np.array(out)

def evaluate(view):
    rr=bookrows(view)
    lag={addr(r,i+1):r.words[i-1] if i>0 and r.cuts[i-1]=='.' else '' for r,i,x,y in edges(rr,True)}
    groups=groupby(list(obs([r for r in rr if r.q=='T'])),lambda t:t.family)
    for f in ('Q','D'):
        v=groups[f]
        for s,test in sorted(groupby(v,lambda t:t.sheet).items()):
            trainset=[t for t in v if t.sheet!=s]
            for level in range(5):
                model=train(trainset,lag,level)
                z=score(model,test,lag,level)
                for local,p in enumerate([logistic(z),logistic(adapt(test,z))]):
                    for t,pi in zip(test,p):
                        yield dict(view=view,family=f,sheet=s,topic='all',level=level,local=local,where=t.where,left=t.left,stem=t.stem,bit=t.bit,prob=round(pi,7))
            # Strict unseen-base test. Remove one of five disjoint groups of stems,
            # determined without using word counts or outcomes. No local adjustment.
            import hashlib
            def half(t):return hashlib.sha256(t.stem.encode()).digest()[0]%5
            for j,targets in groupby(test,half).items():
                a=[t for t in trainset if half(t)!=j]
                for level in (0,1,2,3):
                    p=logistic(score(train(a,lag,level),targets,lag,level))
                    for t,pi in zip(targets,p):
                        yield dict(view=view,family=f,sheet=s,topic='unseen',level=level,local=0,where=t.where,left=t.left,stem=t.stem,bit=t.bit,prob=round(pi,7))
def summary(arr):
    keys='view family topic level local'.split()
    grouped=groupby(arr,lambda a:tuple(a[k] for k in keys))
    for k,v in sorted(grouped.items()):
        for s,z in [('all',v),*sorted(groupby(v,lambda a:a['sheet']).items())]:
            p=np.array([t['prob'] for t in z]);y=np.array([t['bit'] for t in z])
            ok=np.where(y,p,1-p)
            for threshold in (.5,.8,.9,.95):
                keep=np.maximum(p,1-p)>=threshold
                if not keep.any():continue
                yield dict(zip(keys,k))|dict(sheet=s,threshold=threshold,n=int(keep.sum()),hits=int((((p>=.5)==y)&keep).sum()),accuracy=round(((p>=.5)==y)[keep].mean(),5),bits=round(-np.log2(ok[keep]).mean(),6))
if __name__=='__main__':
    data=[d for view in ('ZL','IT','join','agree') for d in evaluate(view)]
    write(B/'forecast.tsv',data)
    write(B/'predict.tsv',list(summary(data)))
