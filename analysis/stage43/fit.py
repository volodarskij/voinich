from pathlib import Path
import sys,re,csv
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'stage35'))
from iv import read
abc='oeaydiklrtnqshcpfmg'
rng=np.random.default_rng(430)
i,j=np.triu_indices(len(abc),1)
def data(book,unit):
    runs=[]; prev=None
    for r in read(book):
        if r.kind not in ('P0','P1') or not all(r.words) or len(' '.join(r.words))<4:
            prev=None
            continue
        if prev!=r.p or r.start:runs.append([])
        runs[-1].append(r)
        prev=None if r.end else r.p
    m=np.zeros((120,2,len(abc),len(abc)))
    for g in runs:
        f=int(re.search(r'\d+',g[0].p)[0])
        groups=[[r.words[0] for r in g]] if unit=='lines' else [r.words for r in g]
        for words in groups:
            if len(words)<(4 if unit=='lines' else 3):continue
            a=[abc.index(w[0]) for w in words]
            np.add.at(m[f,0],(a[:-1],a[1:]),1)
            c=np.bincount(a,minlength=len(abc))
            m[f,1]+=(np.outer(c,c)-np.diag(c))/len(a)
    return m[:,:,i,j]+m[:,:,j,i]
def randomcodes(n):
    return rng.random((n,30)).argsort(1)+2
def hist(c,w):
    x=c[:,i]^c[:,j]
    bins=x+32*np.arange(len(c))[:,None]
    return np.bincount(bins.ravel(),np.broadcast_to(w,x.shape).ravel(),minlength=32*len(c)).reshape(-1,32)
def score(c,w):
    return np.partition(hist(c,w),-3)[:,-3:].sum(1)
def optimize(w):
    c=randomcodes(80)
    s=score(c,w)
    idx=np.arange(len(c))
    for k in range(600):
        d=c.copy()
        a=rng.integers(len(abc),size=len(c))
        b=rng.integers(30,size=len(c))
        d[idx,a],d[idx,b]=c[idx,b],c[idx,a]
        t=score(d,w)
        keep=t>=s
        c[keep]=d[keep]
        s[keep]=t[keep]
    return c[s.argmax()]
def table(file,head):
    t=csv.writer((D/file).open('w'),delimiter='\t',lineterminator='\n')
    t.writerow(head.split())
    return t
codes=table('codes.tsv','unit model '+ ' '.join(abc))
out=table('scores.tsv','unit book model N top3 shuffled delta_pp lo_pp hi_pp K90 masks')
detail=table('masks.tsv','unit book mask pairs count expected')
test=np.arange(120)%3==0
weights=[data('ZL',u)[~test,0].sum(0) for u in ['lines','words']]
joint=sum(w/w.sum() for w in weights)
jointcode=optimize(joint)
for unit in ['lines','words']:
    books={b:data(b,unit) for b in ['ZL','IT']}
    train,null=books['ZL'][~test].sum(0)
    print(unit,'training',train.sum())
    models={'fit':optimize(train),'frequency':optimize(null),'old':np.arange(2,32),'joint':jointcode}
    for name,c in models.items():
        assert len(set(c))==30
        codes.writerow([unit,name,*[f'{v:05b}' for v in c[:len(abc)]]])
    random=randomcodes(10000)
    top=hist(random,train).argsort(1)[:,-3:]
    for book,data0 in books.items():
        z=data0[test]
        z=z[z[:,0].sum(1)>0]
        real,control=z.sum(0)
        n=real.sum()
        boot=rng.integers(len(z),size=(5000,len(z)))
        baseline=np.take_along_axis(hist(random,real),top,axis=1).sum(1)/n
        print(book,len(z),n,'random mean/p95',baseline.mean(),np.quantile(baseline,.95))
        for name,c in models.items():
            w=joint if name=='joint' else null if name=='frequency' else train
            order=hist(c[None],w)[0].argsort()[::-1]
            masks=order[:3]
            k90=1+np.searchsorted(hist(c[None],real)[0,order].cumsum(),.9*n)
            x=c[i]^c[j]
            hit=np.isin(x,masks)
            a,b=z[:,:,hit].sum(2).T
            assert np.isclose(a.sum(),real[hit].sum())
            ci=np.percentile((a[boot].sum(1)/z[:,0].sum(1)[boot].sum(1)-b[boot].sum(1)/z[:,1].sum(1)[boot].sum(1))*100,[2.5,97.5])
            row=[unit,book,name,int(n),a.sum()/n,b.sum()/control.sum(),(a.sum()/n-b.sum()/control.sum())*100,*ci,k90,' '.join(f'{v:05b}' for v in masks)]
            print(*row)
            out.writerow(row)
            if name=='fit':
                for v in masks:
                    for k in np.where(x==v)[0]:
                        detail.writerow([unit,book,f'{v:05b}',abc[i[k]]+abc[j[k]],real[k],control[k]])
