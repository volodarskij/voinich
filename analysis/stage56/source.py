from pathlib import Path
import numpy as np,sys,csv,math
from collections import defaultdict,Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'stage52'))
from records import records,abc
fold={int(r['folio']):int(r['fold']) for r in csv.DictReader(open(D.parent/'stage53/folds.tsv'),delimiter='\t')}
def table(name,cols):
    t=csv.writer((D/name).open('w'),delimiter='\t',lineterminator='\n')
    t.writerow(cols.split())
    return t
def split(w,how):
    n=len(w)
    if n<3:return ('','','')
    k=1 if how=='ends' else n//3
    return w[:k],w[k:-k],w[-k:]
def get(b):
    out=[]
    for r,d,t,s in records(b):
        r.f=d['folio'] or 85
        r.par=d['global_par']
        r.train=fold[r.f]!=0
        out.append(r)
    return out
books={b:get(b) for b in ['ZL','IT']}
def words(b,train):
    return Counter(w for r in books[b] if r.train==train for w in r.words if len(w)>=3)
def runs(b,train):
    allruns=[];chunk=[];prev=None
    for r in books[b]:
        if not r.par or r.par!=prev or r.train!=train:chunk=[]
        prev=r.par
        if not r.par or r.train!=train:continue
        for i,w in enumerate(r.words):
            if w:
                if not chunk:allruns.append(chunk)
                chunk.append((w,r.name,i+1,i==0 or i==len(r.words)-1))
            else:chunk=[]
    return allruns
