from pathlib import Path
import math,sys,numpy as np
from collections import Counter,defaultdict
from functools import lru_cache
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'stage39'))
from source import read,write,FILES
modes=['original','left1','right1','left2','right2','yq','ra','yq_ra','bridge']
def transform(w,m):
 if m=='original':return w
 if m=='bridge':
  a=[t.ljust(2,'~') for t in w]
  return [a[0][:-1]]+sum(([x[-1]+y[0],y[1:-1]] for x,y in zip(a,a[1:])),[])[:-1]+[a[-1][1:]]
 if m.startswith('left'):
  k=int(m[-1]);return [w[0][:-k]]+[x[-k:].rjust(k,'~')+(y[:-k] if i<len(w)-2 else y) for i,(x,y) in enumerate(zip(w,w[1:]))]
 if m.startswith('right'):return [t[::-1] for t in transform([s[::-1] for s in w[::-1]],'left'+m[-1])[::-1]]
 a=w.copy()
 for i in range(len(w)-1):
  if w[i][-1]+w[i+1][0] in m.split('_'):
   a[i]=a[i][:-1];a[i+1]=w[i][-1].upper()+a[i+1]
 return a
def inverse(a,m):
 if m=='original':return a
 if m=='bridge':
  return [(('' if not i else a[i-1][-1])+a[i]+('' if i==len(a)-1 else a[i+1][0])).rstrip('~') for i in range(0,len(a),2)]
 if m.startswith('right'):return [t[::-1] for t in inverse([s[::-1] for s in a[::-1]],'left'+m[-1])[::-1]]
 if m.startswith('left'):
  k=int(m[-1]);return [(x[k:] if i else x)+y[:k].lstrip('~') for i,(x,y) in enumerate(zip(a,a[1:]))]+[a[-1][k:]]
 b=a.copy()
 for i in range(1,len(a)):
  if b[i][:1].isupper():b[i-1]+=b[i][0].lower();b[i]=b[i][1:]
 return b
def chunks(book):
 for r in read(book):
  if r.kind!='P0':continue
  w=[]
  for j,t in enumerate(r.words):
   if not t or (j and r.cuts[j-1]!='.'):
    if len(w)>=2:yield r.q,w
    w=[]
   if t:w.append(t)
  if len(w)>=2:yield r.q,w
def model(C):
 n=C.total();alpha=len(C);trans=defaultdict(Counter)
 for t,c in C.items():
  for x,y in zip('^'+t,t+'$'):trans[x][y]+=c
 den={x:d.total()+23*.5 for x,d in trans.items()}
 @lru_cache(None)
 def cost(t):
  p=1
  for x,y in zip('^'+t,t+'$'):p*=(trans[x][y]+.5)/den.get(x,23*.5)
  return -math.log2((C[t]+alpha*p)/(n+alpha))
 return cost
def run(book):
 corpus=list(chunks(book));qs=sorted(set(q for q,w in corpus))
 raw=Counter(t for q,w in corpus for t in w)
 rows=[];folds=[]
 for m in modes:
  counts=defaultdict(Counter);full=Counter()
  for q,w in corpus:
   a=transform(w,m);assert inverse(a,m)==w
   counts[q].update(a);full.update(a)
  for q in qs:
   train=full-counts[q];cost=model(train)
   bits=sum(n*cost(t) for t,n in counts[q].items())
   test=[w for g,w in corpus if g==q]
   chars=sum(len(t) for w in test for t in w)
   folds.append(dict(mode=m,q=q,bits=bits,chars=chars,unknown=sum(n for t,n in counts[q].items() if t not in train)))
  f=folds[-len(qs):]
  rows.append(dict(mode=m,types=len(full),tokens=full.total(),bpc=sum(x['bits'] for x in f)/sum(x['chars'] for x in f),unknown=sum(x['unknown'] for x in f),wins=sum(x['bits']<y['bits']-1e-8 for x,y in zip(f,folds[:len(qs)]))))
 print(book,len(qs),len(corpus),sum(x['chars'] for x in f))
 write(D/(book+'-cost.tsv'),rows);write(D/(book+'-folds.tsv'),folds)
if __name__=='__main__':
 for b in FILES:run(b)
