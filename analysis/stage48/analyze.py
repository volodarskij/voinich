from pathlib import Path
import numpy as np,sys,re,csv,math
from collections import Counter,defaultdict
from functools import reduce
from operator import xor
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'stage35'))
from iv import read
rng=np.random.default_rng(480)
abc=' _oeaydiklrtnqshcpfmg'
B=999
def table(file,cols):
    t=csv.writer((D/file).open('w'),delimiter='\t',lineterminator='\n')
    t.writerow(cols.split())
    return t
tests=table('tests.tsv','book side feature target statistic observed null z p p_max')
forecast=table('forecast.tsv','book side line word base best p_base p_content')
scores=table('scores.tsv','book side model n accuracy loss gain lo hi')
def fol(r):return int(re.search(r'\d+',r.p)[0])
def context(words):
    x=[abc.index(c) for c in ''.join(words)]
    return dict(words=len(words),chars=len(x),bits_mod8=5*(len(x)+len(words)-1)%8,
        parity=sum(v.bit_count() for v in x)%2,xor=reduce(xor,x),sum7=sum(x)%7,
        sum16=sum(x)%16,sum32=sum(x)%32)
def counts(s):
    v=np.bincount([abc.index(c) for c in s if c in abc],minlength=len(abc)).astype(float)
    return v/np.linalg.norm(v)
def encode(a):return np.unique(a,return_inverse=True)[1]
def data(book):
    return [r for r in read(book) if r.kind in ('P0','P1') and all(r.words) and len(r.words)>=3]
def split(r,side):
    return (r.words[0],r.words[1:]) if side=='first' else (r.words[-1],r.words[:-1])
def scan(book,rows):
    groups=defaultdict(list)
    for r in rows:groups[r.p,r.start,r.end].append(r)
    groups=[g for g in groups.values() if len(g)>=2]
    rows=sum(groups,[])
    n=len(rows)
    print(book,n,len(groups))
    group=np.repeat(np.arange(len(groups)),list(map(len,groups)))
    perm=np.empty((B+1,n),int)
    perm[0]=np.arange(n)
    perm[1:]=(group+rng.random((B,n))).argsort(1)
    assert (group[perm]==group).all()
    results=[]
    lookup=np.arange(n+1)*np.log2(np.maximum(1,np.arange(n+1)))
    for side in ['first','last']:
        edge,rest=zip(*(split(r,side) for r in rows))
        features=[context(w) for w in rest]
        targets=dict(word=encode(edge),length=encode(list(map(len,edge))),initial=encode([w[0] for w in edge]),final=encode([w[-1] for w in edge]))
        for key in features[0]:
            x=encode([v[key] for v in features])
            for target,y in targets.items():
                m=y.max()+1
                base=lookup[n]-lookup[np.bincount(x)].sum()-lookup[np.bincount(y)].sum()
                # Sparse tables for whole words.
                if target=='word':
                    common={w for w,c in Counter(edge).items() if c>=5}
                    y=encode([w if w in common else '_' for w in edge])
                    m=y.max()+1
                    base=lookup[n]-lookup[np.bincount(x)].sum()-lookup[np.bincount(y)].sum()
                xm=x*m
                vals=np.array([(base+lookup[np.bincount(xm+y[o])].sum())/n for o in perm])
                results.append((side,key,target,'MI',vals))
        for key in ['xor','sum32','parity']:
            x=np.array([v[key] for v in features])
            y=np.array([context([w])[key] for w in edge])
            u=(x^y[perm]) if key!='sum32' else (x+y[perm])%32
            vals=np.array([np.bincount(t).max()/n for t in u])
            results.append((side,key,'line','max_share',vals))
        # Compare with interior, then remove the closest word on each side.
        v=np.array(list(map(counts,edge)))
        for trim in [1,2]:
            valid=np.array([len(r.words)>2*trim for r in rows])
            mid=[r.words[trim:-trim] for r in rows]
            a=np.array([counts(''.join(w)) if w else np.zeros(len(abc)) for w in mid])
            # All within-stratum pairs
            h=np.zeros((n,max(map(len,groups)),2))
            starts=np.repeat(np.cumsum([0]+list(map(len,groups[:-1]))),list(map(len,groups)))
            for i,g in enumerate(group):
                j=starts[i]
                k=len(groups[g])
                h[i,:k,0]=v[j:j+k]@a[i]
                h[i,:k,1]=[w in mid[i] for w in edge[j:j+k]]
            sim=h[np.arange(n),perm-starts]
            for j,metric in enumerate(['cosine','copy']):
                results.append((side,'middle'+str(trim),'word',metric,sim[:,valid,j].mean(1)))
            del sim
    mat=np.array([r[-1] for r in results])
    z=(mat-mat.mean(1,keepdims=True))/np.maximum(mat.std(1,keepdims=True),1e-12)
    peak=z.max(0)
    for r,t in zip(results,z):
        *label,v=r
        p=(peak>=t[0]).mean()
        tests.writerow([book,*label,v[0],v[1:].mean(),t[0],(v>=v[0]-1e-12).mean(),p])
        if p<.1:print(*label,*np.round([v[0],v[1:].mean(),t[0],p],5))
train=[r for r in data('ZL') if fol(r)%3]
for book in ['ZL','IT']:
    rows=data(book)
    scan(book,rows)
def predict(side):
    from functools import lru_cache
    vocab=sorted({split(r,side)[0] for r in train})
    idx={w:i for i,w in enumerate(vocab)}
    vec=np.array(list(map(counts,vocab)))
    d=defaultdict(lambda:np.zeros(len(vocab)+1))
    def keys(r):
        return [(),(r.lang,r.start,r.end),(r.lang,r.start,r.end,len(r.words))]
    for r in train:
        for k in keys(r):d[k][idx[split(r,side)[0]]]+=1
    @lru_cache(None)
    def base(ks):
        p=d[()]+.5
        p[-1]=sum(d[()]==1)
        p/=p.sum()
        for k in ks[1:]:
            p=d[k]+64*p
            p/=p.sum()
        return p
    for book in ['ZL','IT']:
        agg=defaultdict(list)
        for r in data(book):
            if fol(r)%3:continue
            w,rest=split(r,side)
            p=base(tuple(keys(r)))
            sim=vec@counts(''.join(r.words[1:-1]))
            q=p.copy()
            q[:-1]*=np.exp(sim)
            q[:-1]*=(1-p[-1])/q[:-1].sum()
            j=idx.get(w,len(vocab))
            guesses=[vocab[t[:-1].argmax()] for t in (p,q)]
            forecast.writerow([book,side,r.name,w,*guesses,p[j],q[j]])
            agg[fol(r)].append([-np.log2(p[j]),-np.log2(q[j]),*(int(a==w) for a in guesses),1])
        s=np.array([np.sum(v,0) for v in agg.values()])
        avg=s.sum(0)/s[:,-1].sum()
        b=s[rng.integers(len(s),size=(5000,len(s)))].sum(1)
        ci=np.percentile((b[:,0]-b[:,1])/b[:,-1],[2.5,97.5])
        for i,name in enumerate(['base','content']):
            scores.writerow([book,side,name,int(s[:,-1].sum()),avg[2+i],avg[i],avg[0]-avg[i],*(ci if i else [0,0])])
        print(book,side,'loss acc gain CI',np.round(avg[:4],5),round(avg[0]-avg[1],5),np.round(ci,5))
for side in ['first','last']:predict(side)
lengths=table('lengths.tsv','book n lines first interior penultimate last last_minus_penultimate')
for book in ['ZL','IT']:
    rows=data(book)
    for n in sorted(set(len(r.words) for r in rows)):
        a=[list(map(len,r.words)) for r in rows if len(r.words)==n]
        a=np.array(a)
        v=[a[:,0].mean(),a[:,1:-1].mean(),a[:,-2].mean(),a[:,-1].mean(),(a[:,-1]-a[:,-2]).mean()]
        lengths.writerow([book,n,len(a),*v])
        if n in [4,6,8,10,12,14]:print(book,n,len(a),np.round(v,3))
    print(book,'sum32',Counter(context(r.words)['sum32'] for r in rows).most_common(3))
# Within-page, paragraph boundary and length controls.
robust=table('robust.tsv','book outcome rows groups estimate low high')
for book in ['ZL','IT']:
    for outcome in ['slope','first','last']:
        groups=defaultdict(list)
        for r in data(book):
            w=r.words
            if len(w)<5:continue
            k=(r.p,r.start,r.end)
            if outcome!='slope':
                k+=(len(split(r,outcome)[0]),len(w)//3)
            groups[k].append(r)
        by=defaultdict(lambda:np.zeros(2))
        n=g=0
        for rows in groups.values():
            if len(rows)<2:continue
            f=fol(rows[0])
            if outcome=='slope':
                x=np.array([len(r.words) for r in rows],float)
                x-=x.mean()
                if not x.any():continue
                y=np.array([len(r.words[-1])-len(r.words[-2]) for r in rows])
                by[f]+=[x@y,x@x]
            else:
                u=np.array([counts(split(r,outcome)[0]) for r in rows])
                v=np.array([counts(''.join(r.words[2:-2])) for r in rows])
                a=u@v.T
                by[f]+=[a.trace()-a.sum()/len(a),len(a)]
            n+=len(rows)
            g+=1
        s=np.array(list(by.values()))
        b=s[rng.integers(len(s),size=(5000,len(s)))].sum(1)
        ci=np.percentile(b[:,0]/b[:,1],[2.5,97.5])
        robust.writerow([book,outcome,n,g,s[:,0].sum()/s[:,1].sum(),*ci])
