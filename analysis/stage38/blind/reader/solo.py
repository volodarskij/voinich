"""One book at a time. python3 solo.py [samples.tsv [solo.tsv]]"""
import os
for var in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[var]='1'
import argparse
import collections as co
import csv
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parent

def auc(y,s):
    if len(set(y))<2:
        return .5
    d=s[y==1]-s[y==0,None]
    return np.mean((d>0)+.5*(d==0))

def features(text):
    pages=co.defaultdict(list)
    dims=[]
    for i,t in enumerate(text):
        words=t.replace('|',' ').split()
        # Logarithms ensure that doubling the number of lines corresponds to
        # a multiplicative change in the expected number of words.
        dims.append([np.log1p(len(words)),np.log(t.count('|')+1)])
        seen=set()
        for w in set(words)-{'?'}:
            seen.add(w)
            for n in range(2,min(len(w),6)):
                seen.add(w[:n]+'*')
                seen.add('*'+w[-n:])
        for w in sorted(seen):
            pages[w].append(i)
    keys=sorted((w for w,x in pages.items() if len(x)>=4),key=lambda w: ('*' in w,w))
    X=np.zeros((len(keys),len(text)),dtype=float)
    for i,key in enumerate(keys):
        X[i,pages[key]]=1
    return np.array(dims),X,keys

def nlog(n):
    return n*np.log(np.maximum(n,1))

def marker(X,keys,y,train):
    # Maximize the improvement in log likelihood over a constant classifier.
    n0,n1=(int((train&(y==k)).sum()) for k in (0,1))
    n=n0+n1
    prior=(1+n1)/(2+n)
    fallback=np.full(len(y),prior)
    if min(n0,n1)<4 or len(keys)==0:
        return fallback,0,0,''
    a,b=X@(train&(y==0)),X@(train&(y==1))
    mi=(nlog(a)+nlog(b)+nlog(n0-a)+nlog(n1-b)
       -nlog(a+b)-nlog(n-a-b)-nlog(n0)-nlog(n1)+nlog(n))
    direction=b/n1-a/n0
    selected=[]
    for sign in (-1,1):
        ind=np.argmax(np.where((direction*sign>0)&(a+b>=4),mi,-1))
        if a[ind]+b[ind]>=4 and sign*direction[ind]>0 and mi[ind]>=4 and abs(direction[ind])>=.21:
            selected.append(ind)
    if not selected:
        return fallback,0,0,''
    # Discard very weak alternatives when the first marker is near perfect.
    strength=max(mi[selected])
    selected=[i for i in selected if mi[i]>=.20*strength]
    match=np.zeros(len(y),int)
    for j,i in enumerate(selected):
        match+=(2**j)*X[i].astype(int)
    s=fallback.copy()
    for z in range(2**len(selected)):
        m=(match==z)&train
        s[match==z]=(y[m].sum()+3*prior)/(m.sum()+3)
    return s,strength,sum(mi[selected]),','.join(keys[i] for i in selected)

def size(dims,y,train):
    # Estimate typical word count conditional on the number of lines,
    # using the pooled within-class slope (regularized towards 1).
    w,l=dims.T
    prior=(1+y[train].sum())/(2+train.sum())
    if min((train&(y==j)).sum() for j in (0,1))<3:
        return np.full(len(y),prior)
    numerator=denominator=.5
    for j in (0,1):
        m=train&(y==j)
        L=l[m]-l[m].mean()
        numerator+=L@w[m]
        denominator+=L@L
    r=w-np.clip(numerator/denominator,0,1.5)*l
    a,b=(r[train&(y==j)] for j in (0,1))
    var=(a.var()*len(a)+b.var()*len(b)+.01)/(len(a)+len(b))
    ll=(r-.5*(a.mean()+b.mean()))*(b.mean()-a.mean())/var
    return 1/(1+np.exp(-np.clip(ll+np.log(prior/(1-prior)),-10,10)))

def predict(rows):
    y=np.array([-1 if r['label']=='?' else int(r['label']) for r in rows])
    g=np.array([r['group'] for r in rows])
    dims,X,keys=features([r['text'] for r in rows])
    known=y>=0
    pcv=np.zeros(len(y))
    dcv=np.zeros(len(y))
    for group in np.unique(g[known]):
        test=g==group
        train=known&~test
        # A fold-specific class proportion anti-correlates with its held-out
        # labels. Compare evidence above that baseline, leaving constants tied.
        prior=(1+y[train].sum())/(2+train.sum())
        def evidence(prob):
            return np.round(np.log(prob/(1-prob))-np.log(prior/(1-prior)),9)
        pcv[test]=evidence(marker(X,keys,y,train)[0][test])
        dcv[test]=evidence(size(dims,y,train)[test])
    pa=auc(y[known],pcv[known])
    da=auc(y[known],dcv[known])
    pred,strong,total,terms=marker(X,keys,y,known)
    code=pa>=.68 and (strong>=16 or (strong>=9 and total>=19))
    valid=code or da>=.68
    if not code:
        pred=size(dims,y,known) if valid else np.full(len(y),(1+y[known].sum())/(2+known.sum()))
    info=[int(valid),int(code),f'{pa:.4f}',f'{da:.4f}',f'{strong:.2f}',f'{total:.2f}',terms]
    return [(r['book'],r['page'],int(p>=.5),f'{p:.9f}',int(valid),int(code))
            for r,p,k in zip(rows,pred,known) if not k],info

def run():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source',type=Path,nargs='?',default=ROOT/'../hide/samples.tsv')
    ap.add_argument('output',type=Path,nargs='?',default=ROOT/'solo.tsv')
    a=ap.parse_args()
    books=co.defaultdict(list)
    with a.source.open(encoding='utf8') as f:
        for r in csv.DictReader(f,delimiter='\t'):
            books[r['book']].append(r)
    audit=a.output.with_name(a.output.stem+'_check.tsv')
    assert len({a.source.resolve(),a.output.resolve(),audit.resolve()})==3
    with a.output.open('w',encoding='utf8',newline='') as f,audit.open('w',encoding='utf8',newline='') as log:
        output=csv.writer(f,delimiter='\t',lineterminator='\n')
        check=csv.writer(log,delimiter='\t',lineterminator='\n')
        output.writerow('book page guess score valid code'.split())
        check.writerow('book valid code auc_marker auc_density strongest sum markers'.split())
        for b,rows in books.items():
            results,info=predict(rows)
            check.writerow([b]+info)
            output.writerows(results)

if __name__=='__main__':
    run()
