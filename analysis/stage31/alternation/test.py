"""Two tests of free variation between unembedded k and t, conditional on full frame and page."""
from pathlib import Path
import sys
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from data31 import *
def sheet(p):return re.match(r'^f[0-9]+',p)[0]
skip={sheet(r['picture']) for r in links}
def sample(book,herb):
 rows=[];edges=[]
 for r in read(book,True):
  if r.kind!='P0' or sheet(r.p) in skip or (r.ill=='H')!=herb:continue
  prev=None
  for j,w in enumerate(r.words):
   if w.count('k')+w.count('t')!=1 or re.search('p|f|c[kt]h',w):continue
   mask=re.sub('[kt]','*',w)
   if prev is not None and j-prev[0]<=3 and mask!=prev[1]:edges.append((len(rows)-1,len(rows)))
   prev=(j,mask)
   rows.append((r.p,mask,j==0,r.q,'t' in w,r.name,j+1,w))
 return rows,edges
def permute(rows,edges,control=False,seed=3105,make=False):
 rng=np.random.default_rng(seed)
 by=defaultdict(list)
 for i,(page,mask,first,*_) in enumerate(rows):by[page,mask,control and first].append(i)
 M=10000
 x=np.tile(np.array([z[4] for z in rows],np.int8),(M,1))
 j0=np.array([i for i,z in enumerate(rows) if z[2]],int)
 movable=set();groups=[]
 for idx in by.values():
  g=np.array(idx);cnt=int(x[0,g].sum())
  if not 0<cnt<len(idx):continue
  movable.update(idx);groups.append(g)
  p=rng.random((M-1,len(idx))).argsort(1)
  x[1:,g]=(p<cnt).astype(np.int8)
 q=np.array([z[3] for z in rows]);a,b=np.array(edges).T
 print('n',len(rows),'t',x[0].sum(),'movable',len(movable),'groups',len(groups),'first',len(j0),'vary',sum(int(i in movable) for i in j0),'edges',len(edges),'vary',sum(i in movable or j in movable for i,j in edges))
 def evaluate(S):
  p=min(1.,2*min(np.mean(S>=S[0]),np.mean(S<=S[0])))
  return np.array([S[0],S[1:].mean(),S[1:].std(),p,*np.quantile(S[1:],[.0125,.9875])])
 def assess(arr):
  return np.array([arr[:,j0].sum(1),(arr[:,a]==arr[:,b]).sum(1)])
 z=assess(x)
 idxq=sorted(set(q));per=np.array([np.array([x[:,j0[q[j0]==r]].sum(1),(x[:,a[q[a]==r]]==x[:,b[q[a]==r]]).sum(1)]) for r in idxq])
 assert np.array_equal(per.sum(0),z)
 for i,name in enumerate(['first_t','adjacent']):
  if control and not i:continue
  v=evaluate(z[i]);dev=per[:,i,0]-per[:,i,1:].mean(1)
  los=v[0]-v[1]-dev
  print(name,'obs exp sd p low high',*np.round(v,4),'dropQ range',*np.round([los.min(),los.max()],3),'contributions',' '.join(r+'=%.2f'%e for r,e in zip(idxq,dev)))
 if make:
  # Zero per-group changes to counts. A random swap is accepted only if it increases the statistic.
  neigh=defaultdict(list)
  for i,j in edges:neigh[i].append(j);neigh[j].append(i)
  for metric in (0,1):
   if control and metric==0:continue
   base=x[1:501].copy()
   score=assess(base)[metric]
   for prob in (.1,.3,1.):
    y=base.copy()
    for k in rng.permutation(len(groups)):
     if rng.random()>=prob:continue
     g=groups[k]
     # Per frame compare current assignment with an independent sample, retain larger local statistic.
     alt=x[501:1001,g]
     if metric==0:
      sel=np.isin(g,j0);gain=(alt[:,sel]-y[:,g[sel]]).sum(1)
     else:
      gain=np.zeros(len(y),int)
      for ii,i in enumerate(g):
       for j in neigh[i]:
        assert j not in g
        gain+=(alt[:,ii]==y[:,j]).astype(int)-(y[:,i]==y[:,j]).astype(int)
     y[:,g]=np.where((gain>0)[:,None],alt,y[:,g])
    inj=assess(y)[metric]
    assert np.all(inj>=score)
    print('positive control statistic',metric,'prob',prob,'mean added %.2f'%(inj-score).mean(),'power',np.mean([np.mean(z[metric]>=v)<=.0125 for v in inj]))
 return movable
if __name__=='__main__':
 for book in FILES:
  for herb in (False,True):
   rows,edges=sample(book,herb)
   for control in (False,True):
    print(book,'H' if herb else 'non-H','first-fixed',control)
    mov=permute(rows,edges,control,make=(book=='ZL' and not herb))
    if not control:
     with (D/(book+('_H' if herb else '_nonH')+'.tsv')).open('w') as f:
      print('page','frame','first','quire','t','locus','index','form','movable','preceding_pair',sep='\t',file=f)
      for i,z in enumerate(rows):print(*z,int(i in mov),int((i-1,i) in edges),sep='\t',file=f)
