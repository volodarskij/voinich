from graph import *
import numpy as np
from itertools import groupby
for b in FILES:
 rows=load(D/(b+'-graph.tsv'));rng=np.random.default_rng(42)
 total=np.zeros((1000,4));start=0
 for p,items in groupby(rows,lambda r:r['page']):
  r=list(items);n=len(r)
  A=np.zeros((n,n),np.int8)
  for i,t in enumerate(r):
   for j in filter(None,t['near'].split(',')):
    k=int(j)-start
    A[i,k]=A[k,i]=2 if r[k]['word']==t['word'] else 1
  P=rng.permuted(np.broadcast_to(np.arange(n),(1000,n)),axis=1);P[0]=np.arange(n)
  M=np.zeros_like(P,dtype=np.int8)
  for lag in range(1,min(9,n)):np.maximum(M[:,lag:],A[P[:,lag:],P[:,:-lag]],out=M[:,lag:])
  total[:,0]+=(M==2).sum(1);total[:,1]+=(M==1).sum(1)
  # A previous neighbour exists if a vertex is not first in its closed neighbourhood.
  rank=np.argsort(P,axis=1)
  total[:,2]+=sum((rank[:,A[i]>0].min(1)<rank[:,i]) for i in range(n) if A[i].any()) if A.any() else 0
  total[:,3]+=n-len(set(t['word'] for t in r))
  start+=n
 assert total[0,2]==sum(t['distance'] in ['0','1'] for t in rows)
 for k,x in zip(['recent_copy','recent_edit_no_copy','any_near','any_copy'],total.T):print(b,k,x[0],x[1:].mean(),np.quantile(x[1:],[.025,.975]),np.mean(x>=x[0]),flush=True)
