from pathlib import Path
import numpy as np,sys,re,csv
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'stage35'))
from iv import read
abc=' _oeaydiklrtnqshcpfmg'
rng=np.random.default_rng(51)
def table(name,cols):
    t=csv.writer((D/name).open('w'),delimiter='\t',lineterminator='\n')
    t.writerow(cols.split())
    return t
def fol(r):return int(re.search(r'\d+',r.p)[0])
def runs(book):
    groups=[];prev=None
    for r in read(book):
        r.s=' '.join(r.words)
        if r.kind not in ('P0','P1') or not all(r.words) or len(r.s)<16:
            prev=None
            continue
        if prev!=r.p or r.start:groups.append([])
        groups[-1].append(r)
        prev=None if r.end else r.p
    return [g for g in groups if len(g)>=3]
symbols=[a+b for a in abc[2:] for b in ' '+abc[2:]]
V=len(symbols)
S={s:i for i,s in enumerate(symbols)}
def norm(a):return a/a.sum(-1,keepdims=True)
def pack(groups):
    gs=sorted(groups,key=len,reverse=True)
    bytime=[[g[t] for g in gs if len(g)>t] for t in range(max(map(len,gs)))]
    return [np.array([S[r.s[:2]] for r in rr]) for rr in bytime],bytime
def forward(x,pi,A,E):
    state=np.broadcast_to(pi,(len(x[0]),len(pi)))
    al=[];ll=0.
    for y in x:
        v=state[:len(y)]*E[:,y].T
        ll+=np.log(v.sum(1)).sum()
        al.append(norm(v))
        state=al[-1]@A
    return al,ll
def fit(x,k,p,strength=8):
    best=-np.inf
    for start in range(3):
        pi=np.ones(k)/k
        A=norm(rng.gamma(.6,1,(k,k)))
        E=norm(rng.gamma(.5,1,(k,V))*p)
        for step in range(60):
            al,ll=forward(x,pi,A,E)
            trans=np.full((k,k),4/k)
            emit=np.tile(strength*p,(k,1))
            gamma=al[-1]
            for t in range(len(x)-1,-1,-1):
                np.add.at(emit.T,x[t],gamma)
                if t:
                    n=len(gamma)
                    prev=al[t-1][:n]
                    ratio=gamma/(prev@A)
                    trans+=A*(prev.T@ratio)
                    gamma=al[t-1].copy()
                    gamma[:n]*=ratio@A.T
            assert np.allclose(gamma.sum(1),1)
            pi=norm(gamma.sum(0)+4/k)
            A=norm(trans)
            E=norm(emit)
        ll=forward(x,pi,A,E)[1]
        if ll>best:best=ll;params=pi,A,E
    return params
def train(gs):
    x,_=pack(gs)
    c=np.zeros((V,V))
    for a,b in zip(x,x[1:]):np.add.at(c,(a[:len(b)],b),1)
    p=norm(c.sum(0)+.05)
    mark=norm(c+32*p)
    first=norm(c.reshape(19,20,V).sum(1)+32*p)
    smooth=norm(c+32*np.repeat(first,20,axis=0))
    return (p,mark,smooth),x,norm(np.bincount(np.concatenate(x),minlength=V)+.05)
def predict(gs,base,models):
    x,rows=pack(gs)
    p,m,h=base
    prev=np.concatenate([a[:len(b)] for a,b in zip(x,x[1:])])
    targets=np.concatenate(x[1:])
    rr=sum(rows[1:],[])
    out={'freq':np.tile(p,(len(prev),1)),'markov':m[prev],'backoff':h[prev]}
    for k,(pi,A,E) in models.items():
        al,_=forward(x,pi,A,E)
        pure=[];reset=[]
        prior=pi
        for t,y in enumerate(x[1:]):
            pure.append(al[t][:len(y)]@A@E)
            reset.append(norm(prior*E[:,x[t][:len(y)]].T)@A@E)
            prior=prior@A
        out['H'+str(k)]=np.vstack(pure)
        out['reset'+str(k)]=np.vstack(reset)
        assert np.allclose(pure[0],reset[0])
    res={}
    for name,q in out.items():
        assert np.allclose(q.sum(1),1)
        res[name]=np.column_stack([-np.log2(q[np.arange(len(rr)),targets]),q.argmax(1)==targets,q.argmax(1)])
    return rr,res
ks=[2,4,8,16,32]
tr=[g for g in runs('ZL') if fol(g[0])%3]
folds={int(f):i%3 for i,f in enumerate(rng.permutation(sorted({fol(g[0]) for g in tr})))}
cv=table('cv.tsv','fold model n loss accuracy')
tot={k:0 for k in ks}
for j in range(3):
    trainset=[g for g in tr if folds[fol(g[0])]!=j]
    dev=[g for g in tr if folds[fol(g[0])]==j]
    base,x,p=train(trainset)
    models={k:fit(x,k,p) for k in ks}
    rr,res=predict(dev,base,models)
    for name,v in res.items():cv.writerow([j,name,len(rr),*v[:,:2].mean(0)])
    for k in ks:tot[k]+=res['H'+str(k)][:,0].sum()
    print('fold',j,tot)
chosen=min(tot,key=tot.get)
print('CV',chosen,{k:v/1140 for k,v in tot.items()})
base,x,p=train(tr)
models={k:fit(x,k,p) for k in ks}
np.savez(D/'params.npz',symbols=symbols,selected=chosen,**{f'{name}{k}':v for k,params in models.items() for name,v in zip(['pi','A','E'],params)})
scores=table('scores.tsv','book model N loss accuracy gain_vs_markov lo hi')
forecast=table('forecast.tsv','book address actual model predicted loss')
effects=table('effects.tsv','book reference n gain lo hi')
for book in ['ZL','IT']:
    gs=[g for g in runs(book) if fol(g[0])%3==0]
    rr,res=predict(gs,base,models)
    f=np.array([fol(r) for r in rr])
    ids=np.unique(f)
    boot=rng.integers(len(ids),size=(5000,len(ids)))
    def diff(a,b,mask):
        g=res[a][:,0]-res[b][:,0]
        s=np.array([[g[(f==i)&mask].sum(),sum((f==i)&mask)] for i in ids])
        bs=s[boot].sum(1)
        return [g[mask].mean(),*np.percentile(bs[:,0]/bs[:,1],[2.5,97.5])]
    allrows=np.ones(len(rr),bool)
    later=np.arange(len(rr))>=len(gs)
    key='H'+str(chosen)
    for name,v in res.items():
        row=[book,name,len(rr),*v[:,:2].mean(0),*diff('markov',name,allrows)]
        scores.writerow(row)
        print(book,name,np.round(row[3:],4))
        for r,(loss,_,guess) in zip(rr,v):forecast.writerow([book,r.name,r.s[:2],name,symbols[int(guess)],loss])
    for name in ['freq','markov','backoff','reset'+str(chosen)]:
        mask=later if name.startswith('reset') else allrows
        effects.writerow([book,name,sum(mask),*diff(name,key,mask)])
states=table('states.tsv','state start top_next prob_next token1 token2 token3')
pi,A,E=models[chosen]
for j,(a,e) in enumerate(zip(A,E)):
    states.writerow([j+1,pi[j],a.argmax()+1,a.max(),*[symbols[i] for i in e.argsort()[::-1][:3]]])
# Independent likelihood check for the first three observations.
a,b,c=[t[0] for t in x[:3]]
joint=(pi*E[:,a])[:,None,None]*A[:,:,None]*E[None,:,b,None]*A[None,:,:]*E[None,None,:,c]
assert np.isclose(joint.sum(),np.exp(forward([t[:1] for t in x[:3]],pi,A,E)[1]))
sensitivity=table('sensitivity.tsv','book strength seed loss gain_freq gain_reset_later')
for strength in [2,8,32]:
    for seed in range(5):
        rng=np.random.default_rng(5100+seed)
        params=fit(x,chosen,p,strength)
        for book in ['ZL','IT']:
            gs=[g for g in runs(book) if fol(g[0])%3==0]
            rr,res=predict(gs,base,{chosen:params})
            loss=res[key][:,0]
            sensitivity.writerow([book,strength,seed,loss.mean(),(res['freq'][:,0]-loss).mean(),(res['reset'+str(chosen)][:,0]-loss)[len(gs):].mean()])
