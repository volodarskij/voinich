import csv,re
from pathlib import Path
import numpy as np
from collections import defaultdict
D=Path(__file__).resolve().parent
F='qok qot ok ot ch sh da ol or al ar'.split()+['other']
K=len(F)
def family(w):
 return next(i for i,f in enumerate(F) if f=='other' or w.startswith(f))
def run(book,mode):
 rows=list(csv.DictReader(open(D.parent/'runs'/(book+'-words.tsv')),delimiter='\t'))
 groups=defaultdict(list);edges=[]
 for i,r in enumerate(rows):
  w=r['word'];p=r['page']
  key=(p,w[0],w[-1])
  if mode=='pos':key+=(bool(r['left']),bool(r['right']))
  if mode=='length':key+=(len(w),)
  groups[key].append(i)
  if r['right'] and i+1<len(rows):
   s=rows[i+1]
   if r['right']==s['word'] and s['left']==w and s['id'].split('.w')[0]==r['id'].split('.w')[0]:
    edges.append((i,i+1,int(re.search(r'\d+',p)[0])%2,int('v' in p)))
 a,b,odd,verso=np.array(edges).T
 idx=np.array([i for g in groups.values() for i in g])
 base=np.repeat(np.cumsum([len(g) for g in groups.values()]),[len(g) for g in groups.values()])
 f=np.array([family(r['word']) for r in rows]);word=np.unique([r['word'] for r in rows],return_inverse=True)[1]
 names=[x+'>'+y for x in F for y in F]+['same','same_distinct','kt_match','odd_diff','verso_diff']
 def stats(order):
  x=f[order[a]];y=f[order[b]]
  same=(x==y)&(x<K-1)
  distinct=same&(word[order[a]]!=word[order[b]])
  kt=(x<4)&(y<4)&(x%2==y%2)
  def diff(g):return distinct[g==1].mean()-distinct[g==0].mean()
  return np.r_[np.bincount(x*K+y,minlength=K*K),same.sum(),distinct.sum(),kt.sum(),diff(odd),diff(verso)]
 rng=np.random.default_rng(433)
 order=np.arange(len(rows));out=[stats(order)]
 for _ in range(1999):
  order[idx]=idx[np.argsort(base+rng.random(len(idx)))]
  out.append(stats(order))
 t=np.array(out);sd=t.std(0);mu=t.mean(0)
 z=np.abs(t-mu)/np.where(sd<1e-8,np.inf,sd)
 active=(mu>=20)&(sd>=1)
 active[-5:]=True
 mx=z[:,active].max(1)
 with open(D/(book+'-'+mode+'.tsv'),'w') as h:
  print('test','obs','null','z','pmax',sep='\t',file=h)
  for j in np.where(active)[0]:
   print(names[j],t[0,j],t[1:,j].mean(),z[0,j],(mx>=z[0,j]-1e-9).mean(),sep='\t',file=h)
 print(book,mode,len(a),active.sum(),flush=True)
for mode in ['base','pos','length']:
 for book in ['ZL','IT']:run(book,mode)
