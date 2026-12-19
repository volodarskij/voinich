"""Joint reading of copies in samples.tsv. Requires just Python 3 and NumPy."""
import os
for var in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[var]='1'
import collections as co
import csv
from pathlib import Path
import numpy as np
from features import test_models, auc

ROOT=Path(__file__).resolve().parent
BOOKS=co.defaultdict(list)
with (ROOT/'../hide/samples.tsv').open(encoding='utf-8') as f:
    for row in csv.DictReader(f, delimiter='\t'):
        BOOKS[row['book']].append((row['page'],row['group'],
            int(row['label']) if row['label']!='?' else -1, row['text']))

def split(book):
    p,g,y,t=zip(*BOOKS[book])
    return np.array(p),np.array(g),np.array(y),t

def layout(text):
    return tuple(len(line.split()) for line in text.split('|'))

def canonical(t):
    alphabet=''.join(c for c,n in co.Counter(''.join(t)).most_common() if c not in '| ?')
    table=str.maketrans(alphabet,'abcdefghijklmnopqrstuvwxyz'[:len(alphabet)])
    return [s.translate(table) for s in t]

# The modal corpus after frequency ranking and sorting. Labels play no role.
classes=co.defaultdict(list)
for b in BOOKS:
    classes[tuple(sorted(canonical(split(b)[-1])))].append(b)
modal=max(classes.values(),key=len)
p0,g0,y0,t0=split(modal[0])
T0=canonical(t0)
base={layout(s):i for i,s in enumerate(T0)}
assert len(base)==len(T0)
W0=[s.replace('|',' ').split() for s in T0]

def align(t):
    idx=[base.get(layout(s),-1) for s in t]
    votes=co.defaultdict(co.Counter)
    for s,i in zip(t,idx):
        if i<0:
            continue
        for word,ref in zip(s.split(),T0[i].split()):
            if len(word)==len(ref):
                for x,z in zip(word,ref):
                    votes[x][z]+=1
    table={x:cc.most_common(1)[0][0] for x,cc in votes.items()}
    assert len(set(table.values()))==len(table)
    T=[s.translate(str.maketrans(table)) for s in t]
    if -1 in idx:
        wd=[set(v.split()) for v in T0]
        idx=[int(np.argmax([len(w.intersection(v)) for w in wd]))
             for v in [set(s.split()) for s in T]]
    assert sorted(idx)==list(range(len(T0)))
    return np.array(idx),T

def compare(t):
    idx,T=align(t)
    W=[s.replace('|',' ').split() for s in T]
    N=np.array([len(W0[i]) for i in idx])
    D=N-np.array(list(map(len,W)))
    if np.any(D):
        # Deleted words only. Separators may disappear when a line is emptied.
        for words,i in zip(W,idx):
            pool=iter(W0[i])
            assert all(w in pool for w in words)
        return 'thinning',idx,(D,N)
    diffs=[]
    for words,i in zip(W,idx):
        change=[w for w,z in zip(words,W0[i]) if w!=z]
        assert len(change)<=1
        diffs.append(change[0] if change else '')
    return ('word' if any(diffs) else 'copy'),idx,np.array(diffs)

def score(kind,x,y,train):
    prior=(1+y[train].sum())/(2+train.sum())
    if kind=='thinning':
        d,n=x
        rates=[]
        for label in (0,1):
            m=train&(y==label)
            rates.append((1+d[m].sum())/(2+n[m].sum()))
        p,q=rates
        ll=d*np.log(q/p)+(n-d)*np.log((1-q)/(1-p))+np.log(prior/(1-prior))
        return 1/(1+np.exp(-np.clip(ll,-15,15)))
    scores=np.full(len(y),prior)
    for word in sorted(set(x)-{''}):
        m=train&(x==word)
        scores[x==word]=(y[m].sum()+prior)/(1+m.sum())
    return scores

def cv(kind,x,y,g):
    s=np.zeros(len(y))
    for group in np.unique(g[y>=0]):
        test=g==group
        s[test]=score(kind,x,y,(y>=0)&~test)[test]
    return s

def run():
    data={b:compare(split(b)[-1]) for b in BOOKS}
    unchanged=[b for b,(kind,idx,x) in data.items() if kind=='copy']
    assert set(unchanged)==set(modal)
    ys=[]
    for b,(kind,idx,x) in data.items():
        p,g,y,t=split(b)
        assert np.array_equal(y[np.argsort(idx)]<0,y0<0)
        assert np.array_equal(g[:,None]==g,g0[idx,None]==g0[idx])
        if kind=='copy':
            ys.append(y[np.argsort(idx)][y0>=0])
    nulls={}
    for mode,V,P in test_models([t for i,t in enumerate(T0) if y0[i]>=0],
                                g0[y0>=0],ys,draws=999):
        for b,v,p in zip(unchanged,V,P):
            nulls.setdefault(b,[]).append((v.max(),p))
    out=[]
    audit=[]
    for b,(kind,idx,x) in data.items():
        p,g,y,t=split(b)
        k=y>=0
        if kind=='copy':
            best,p1=nulls[b][0]
            p2=nulls[b][1][1]
            valid=int(max(p1,p2)*len(unchanged)<=.05)
            code=0
            s=np.full(len(y),(1+y[k].sum())/(2+k.sum()))
            audit.append((b,kind,'',f'{best:.4f}',f'{p1:.3f}',f'{p2:.3f}'))
        else:
            c=cv(kind,x,y,g)
            a=auc(y[k],c[k])
            valid=int(a>.70)
            code=int(valid and kind=='word' and all(
                len(set(y[(x==w)&k]))==1 for w in set(x)-{''}))
            n=(x!='').sum() if kind=='word' else '-'
            audit.append((b,kind,n,f'{a:.4f}','',''))
            s=score(kind,x,y,k)
        for i in np.flatnonzero(~k):
            out.append((b,p[i],int(s[i]>=.5),f'{s[i]:.9f}',valid,code))
    assert len(out)==len({(r[0],r[1]) for r in out})==sum(
        row[2]<0 for rs in BOOKS.values() for row in rs)
    assert all(r[j] in (0,1) for r in out for j in (2,4,5))
    for name,rows,header in [
        ('guesses.tsv',out,'book page guess score valid code'),
        ('joint_check.tsv',audit,'book kind n_changed auc_or_max p_global p_within')]:
        with (ROOT/name).open('w',encoding='utf8',newline='') as f:
            w=csv.writer(f,delimiter='\t',lineterminator='\n')
            w.writerow(header.split())
            w.writerows(rows)

if __name__=='__main__':
    run()
