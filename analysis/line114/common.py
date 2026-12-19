from pathlib import Path
import numpy as np,csv,sys
from collections import defaultdict,Counter
P=Path(__file__).resolve().parent
globals().update(dict(np.load(P.parent/'states/lines.npz')))
sys.path.insert(0,str(P.parent/'vectors'))
from model import net
D=len(signs);focus=np.unique(pages[split==2]);I=np.eye(D,dtype='f')
words=[np.split(X[i,:n],np.flatnonzero(np.diff(W[i,:n]))+1) for i,n in enumerate(lens)]
def save(name,h,rows):
 with open(P/(name+'.tsv'),'w') as f:
  w=csv.writer(f,delimiter='\t');w.writerow(h.split());w.writerows(rows)
def metric(q,t):
 return [(q.argmax(1)==t).sum(),(q.argmax(1)==t).mean(),-np.log2(q[np.arange(len(t)),t]).mean()]
def fit(x,target,train,n):
 return np.mean([net(x[train],target[train],x[~train],n,'joint',s) for s in [51,52,53]],0)
def records(R,y,line):
 for key,q in R.items():
  assert np.allclose(q.sum(1),1)
  for p in ['all',*focus]:
   m=pages[line]==p if p!='all' else np.ones(len(y),bool)
   yield [key,p,m.sum(),*metric(q[m],y[m])]
def changes(R,y,line,comp):
 rng=np.random.default_rng(53)
 groups=[np.unique(line[pages[line]==p]) for p in focus]
 draw=np.hstack([rng.choice(g,(5000,len(g))) for g in groups])
 for u,v in comp:
  a,b=R[u],R[v];h=(b.argmax(1)==y).astype(int)-(a.argmax(1)==y)
  s=np.log2(b[np.arange(len(y)),y]/a[np.arange(len(y)),y])
  N,H,S=[np.bincount(line,weights=w,minlength=len(lens))[draw].sum(1) for w in [None,h,s]]
  yield [u,v,sum(h>0),sum(h<0),h.mean(),*np.percentile(H/N,[2.5,97.5]),s.mean(),*np.percentile(S/N,[2.5,97.5])]
head='model page n hits accuracy bits'
ch='base candidate gained lost delta lo hi savedBits loBits hiBits'
