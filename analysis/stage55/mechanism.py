from pathlib import Path
import numpy as np,sys,csv,json
from collections import defaultdict,Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'stage52'))
from records import records,abc
rng=np.random.default_rng(550)
fold={int(r['folio']):int(r['fold']) for r in csv.DictReader(open(D.parent/'stage53/folds.tsv'),delimiter='\t')}
letters=abc[2:]
pos=['first','inner','last','single']
features=[p+'_'+a for p in pos for a in letters]
def table(file,cols):
    t=csv.writer((D/file).open('w'),delimiter='\t',lineterminator='\n')
    t.writerow(cols.split())
    return t
def norm(a):return a/a.sum(-1,keepdims=True)
def soft(a):return norm(np.exp(a-a.max(1,keepdims=True)))
def profile(words):
    x=np.zeros((4,len(letters)),int)
    for w in words:
        for i,c in enumerate(w):
            j=3 if len(w)==1 else 0 if i==0 else 2 if i==len(w)-1 else 1
            x[j,letters.index(c)]+=1
    return x.ravel()
def nmf(x,k):
    p=norm(x.sum(0)+.5)
    best=-np.inf
    for _ in range(3):
        W=norm(rng.random((len(x),k)))
        H=norm(p*rng.gamma(2,1,(k,x.shape[1])))
        for step in range(100):
            r=x/(W@H)
            H=norm(H*(W.T@r)+48*p)
            W=norm(W*((x/(W@H))@H.T)+.4)
        ll=(x*np.log(W@H)).sum()
        if ll>best:best=ll;result=W,H
    return result
def infer(a,H):
    w=np.full((len(a),len(H)),1/len(H))
    for _ in range(50):w=norm(w*((a/(w@H))@H.T)+.4)
    return w
def rows(book):
    out=[]
    for i,(r,d,t,s) in enumerate(records(book)):
        if not d['global_par'] or r.hand=='-' or not any(r.words):continue
        r.num=i;r.par=d['global_par'];r.f=d['folio'] or 85;r.fold=fold[r.f]
        r.section=(r.hand,r.lang,r.ill);r.spread=d['spread']
        r.good=all(r.words)
        r.words=[w for w in r.words if w]
        r.x=profile(r.words)
        out.append(r)
    return out
def adjacent(r,s):return r.num+1==s.num
def stats(delta,f):
    ids,inv=np.unique(f,return_inverse=True)
    bs=rng.integers(len(ids),size=(3000,len(ids)))
    y=np.bincount(inv,weights=delta)[bs].sum(1)/np.bincount(inv)[bs].sum(1)
    return [delta.mean(),*np.percentile(y,[2.5,97.5])]
def km(x,k):
    best=np.inf
    for _ in range(6):
        c=x[rng.choice(len(x),k,replace=False)]
        for t in range(35):
            dist=((x[:,None]-c)**2).sum(2)
            a=dist.argmin(1)
            new=np.array([x[a==j].mean(0) if j in a else c[j] for j in range(k)])
            if np.allclose(new,c):break
            c=new
        score=((x-c[a])**2).sum()
        if score<best:best=score;cent=c
    return cent
def encode(w,c):
    return np.eye(len(c))[((w[:,None]-c)**2).sum(2).argmin(1)]
def fitpred(t,z,y):
    # Ridge with training-only centering. The intercept is free.
    u=t-t.mean(0)
    return y.mean(0)+(z-t.mean(0))@np.linalg.solve(u.T@u+10*np.eye(u.shape[1]),u.T@y)
def getpairs(rows,level):
    if level=='paragraph':
        g=defaultdict(list)
        for r in rows:g[r.par].append(r)
        a=list(g.values())
        return [(u[0],v[0],sum(r.x for r in u),sum(r.x for r in v)) for u,v in zip(a,a[1:]) if u[0].p==v[0].p and v[0].par==u[0].par+1 and min(sum(len(r.words) for r in t) for t in (u,v))>=16]
    return [(u,v,u.x,v.x) for u,v in zip(rows,rows[1:]) if adjacent(u,v) and u.p==v.p and u.good and v.good and min(len(u.words),len(v.words))>=3 and (u.par==v.par)==(level=='line')]
def design(pairs,H,centers):
    u,v,a,b=zip(*pairs)
    w=infer(np.array(a),H)
    length=np.array(a).sum(1)
    L=np.clip((length-np.mean(length_ref))/np.std(length_ref),-3,3)[:,None]
    return {'base':np.zeros((len(a),1)),'length':L,'smooth':w,'counter':np.c_[w,L,L*w],
            **{'K'+str(k):encode(w,c) for k,c in centers.items()}}
def baseline(train,test):
    sums=defaultdict(lambda:np.zeros(76))
    for u,v,a,b in train:
        for key in [(),v.section,(v.section,u.start,v.start)]:sums[key]+=b
    p=norm(sums[()]+.5)
    def one(u,v):
        q=norm(sums[v.section]+400*p)
        return norm(sums[v.section,u.start,v.start]+400*q)
    return np.array([one(u,v) for u,v,a,b in test])
books={b:rows(b) for b in ['ZL','IT']}
if __name__=='__main__':
    scores=table('forecast.tsv','book unit model pairs base_mse mse gain_percent low high')
    comparisons=table('compare.tsv','book unit model vs gain_percent low high')
    reuse=table('reuse.tsv','book fold cluster hand1 hand2 hand3 hand4 hand5')
    result=defaultdict(list)
    for j in range(3):
        pars=defaultdict(list)
        for r in books['ZL']:
            if r.fold!=j:pars[r.par].extend(r.words)
        _,H=nmf(np.array([profile(w) for w in pars.values() if len(w)>=16]),16)
        for unit in ['line','cross','paragraph']:
            train=[p for p in getpairs(books['ZL'],unit) if p[0].fold!=j]
            length_ref=np.array([p[2].sum() for p in train])
            w=infer(np.array([p[2] for p in train]),H)
            centers={k:km(w,k) for k in [2,4,8,16]}
            t=design(train,H,centers)
            y=norm(np.array([p[3] for p in train]))-baseline(train,train)
            for book,rr in books.items():
                test=[p for p in getpairs(rr,unit) if p[0].fold==j]
                if not test:continue
                assert all(p[1].fold==j for p in test)
                z=design(test,H,centers)
                truth=norm(np.array([p[3] for p in test]))-baseline(train,test)
                losses={k:((truth-fitpred(t[k],z[k],y))**2).sum(1) for k in z}
                result[book,unit].append(([p[0].f for p in test],losses))
                if unit=='line':
                    for cl in range(8):
                        hist=Counter(p[0].hand for p,row in zip(test,z['K8']) if row[cl])
                        reuse.writerow([book,j,cl,*[hist[h] for h in '12345']])
    for (book,unit),parts in result.items():
        f=np.concatenate([a for a,l in parts])
        loss={k:np.concatenate([l[k] for a,l in parts]) for k in parts[0][1]}
        base=loss['base'].mean()
        for k,l in loss.items():
            scores.writerow([book,unit,k,len(l),base,l.mean(),*stats(100*(loss['base']-l)/base,f)])
        for k,ref in [('counter','smooth'),('smooth','K8'),('smooth','K16')]:
            comparisons.writerow([book,unit,k,ref,*stats(100*(loss[ref]-loss[k])/loss[ref].mean(),f)])
