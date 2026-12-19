"""Cross-fitted shared hidden Markov states from EVA word endings."""
from chain import D,FILES,chunks,write
from source import read
from collections import defaultdict
import re
import numpy as np

def variants(w):
    for a,b in [('o','qo'),('ch','sh'),('k','t'),('a','o'),('d','s')]:
        for z,h in enumerate((a,b)):
            if w.startswith(h) and len(w)>len(h):
                yield a+'/'+b,w[len(h):],z
    # Compare one or two consecutive e, and optional d before final y.
    if len(re.findall('e+',w))==1:
        m=re.search('e+',w)
        if m.end()-m.start()<=2 and m.start()>0 and m.end()<len(w):
            yield 'e/ee',w[:m.start()]+'_'+w[m.end():],int('ee' in w)
    if w.endswith('y'):
        stem=w[:-1].removesuffix('d')
        if stem and not stem.endswith('d'):
            yield 'y/dy',stem,int(w.endswith('dy'))

def norm(a):
    return a/a.sum(-1,keepdims=True)

def hmm(x,train,n,k=3):
    rng=np.random.default_rng(42)
    A=norm(np.eye(k)*2+np.ones((k,k)))
    E=norm(rng.uniform(.2,2,(k,n)))
    pi=np.ones(k)/k
    idx=[np.flatnonzero(train & (col>=0)) for col in x.T]
    for _ in range(15):
        f=[]
        for t,I in enumerate(idx):
            prior=pi if not t else f[-1][I]@A
            a=np.zeros((len(x),k))
            a[I]=norm(prior*E.T[x[I,t]])
            f.append(a)
        N=np.full_like(A,.5)
        M=np.full_like(E,.5)
        back=np.ones_like(f[0])
        for t in reversed(range(len(idx))):
            I=idx[t]
            g=norm(f[t][I]*back[I])
            for s in range(k):
                M[s]+=np.bincount(x[I,t],weights=g[:,s],minlength=n)
            if t:
                b=back[I]*E.T[x[I,t]]
                prev=f[t-1][I]
                N+=A*(prev.T@(b/((prev@A)*b).sum(1,keepdims=True)))
                back[I]=norm(b@A.T)
            else:
                pi=norm(g.sum(0)+.5)
        A,E=norm(N),norm(M)
    # Only observations strictly before the predicted word enter its features.
    states=np.zeros((*x.shape,k))
    states[:,0]=pi
    for t in range(1,x.shape[1]):
        I=np.flatnonzero(x[:,t]>=0)
        states[I,t]=norm(states[I,t-1]*E.T[x[I,t-1]])@A
    return states,A,E

def fit(X,y,offset,train):
    a=X[train]
    b=np.zeros(X.shape[1])
    for _ in range(7):
        p=1/(1+np.exp(-offset[train]-a@b))
        H=a.T@(a*(p*(1-p))[:,None])+3*np.eye(len(b))
        b+=np.linalg.solve(H,a.T@(y[train]-p)-3*b)
    return X@b

def run(book):
    q,lines=zip(*chunks(book))
    q=np.array(q)
    meta=[]
    for r in read(book):
        if r.kind!='P0': continue
        for t,w in enumerate(r.words[1:],1):
            if w and r.words[t-1] and r.cuts[t-1]=='.':
                meta.append((r.lang,t==1,t==len(r.words)-1,r.words[t-1],w))
    assert [(a,b) for l in lines for a,b in zip(l,l[1:])]==[(m[3],m[4]) for m in meta]
    lang=np.unique([m[0] for m in meta],return_inverse=True)[1]
    features=np.c_[np.eye(lang.max()+1)[lang],np.array([m[1:3] for m in meta],float)]
    start=np.cumsum([0]+[len(l)-1 for l in lines[:-1]])
    abc=sorted({w[-1] for l in lines for w in l})
    n=len(abc)
    x=np.full((len(lines),max(map(len,lines))),-1)
    groups=defaultdict(list)
    for i,l in enumerate(lines):
        for j,w in enumerate(l):
            x[i,j]=abc.index(w[-1])
            if j:
                for family,stem,z in variants(w):
                    groups[family].append((i,j,stem,z))
    data={}
    for family,rows in groups.items():
        i,j,stem,y=zip(*rows)
        data[family]=np.array(i),np.array(j),np.unique(stem,return_inverse=True)[1],np.array(y)
    folds=[]
    profiles=[]
    for fold in sorted(set(q)):
        S,A,E=hmm(x,q!=fold,n)
        for s in range(len(A)):
            profiles.append(dict(fold=fold,state=s,stay=A[s,s],**dict(zip(abc,E[s]))))
        for family,(i,j,u,y) in data.items():
            train=q[i]!=fold
            c=np.bincount(u[train],minlength=u.max()+1)[u]
            z=np.bincount(u[train],weights=y[train],minlength=u.max()+1)[u]
            ok=(z>0)&(z<c)
            test=ok&~train
            if not test.any():continue
            base=np.log((z+.5)/(c-z+.5))
            L=np.eye(n)[x[i,j-1]]
            H=S[i,j]
            # scale state features to comparable variance across folds
            H=(H-H[train].mean(0))/np.maximum(.05,H[train].std(0))
            C=np.c_[L,features[start[i]+j-1]]
            row=dict(family=family,fold=fold,N=int(test.sum()))
            for name,F in [('base',None),('last',L),('state',H),('both',np.c_[L,H]),('control',C),('full',np.c_[C,H])]:
                logits=base if F is None else base+fit(F,y,base,train&ok)
                row[name]=np.logaddexp(0,(1-2*y[test])*logits[test]).mean()/np.log(2)
            folds.append(row)
    write(D/f'{book}-latent-folds.tsv',folds)
    write(D/f'{book}-latent-profiles.tsv',profiles)
    out=[]
    for family in data:
        rows=[r for r in folds if r['family']==family]
        N=sum(r['N'] for r in rows)
        out.append(dict(family=family,N=N,**{m:round(sum(r[m]*r['N'] for r in rows)/N,6) for m in ['base','last','state','both','control','full']},
                        control_wins=sum(r["full"]<r["control"] for r in rows),wins=sum(r['both']<r['last'] for r in rows),folds=len(rows)))
    write(D/f'{book}-latent.tsv',out)

if __name__=='__main__':
    for book in FILES:run(book)
