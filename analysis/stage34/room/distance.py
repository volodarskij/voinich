from pathlib import Path
import os,sys,itertools
from fractions import Fraction
HERE=Path(__file__).resolve().parent
os.chdir(HERE)
sys.path.insert(0,str(HERE.parent))
from source import *
import numpy as np
D=load('gapscans.tsv')
x=np.array(list(map(int,Path('distance.txt').read_text().split())))
assert len(x)==len(D) and all(n==int(z['blind']) for n,z in enumerate(D))
y=np.array([z['tail'] in 'mg' for z in D])
for i in (True,False):print(i,len(x[y==i]),x[y==i],x[y==i].mean()/10,np.median(x[y==i])/10,(x[y==i]<=2).sum())
for z,s in zip(D,x):z['distance']=s
write('gap_result.tsv',D)
# Conditional permutation distribution as a convolution across pages, all assignments equiprobable.
dist=Counter({0:1})
obs=0
for p in sorted(set(z['id'].split('.')[0] for z in D)):
 t=[z['id'].split('.')[0]==p for z in D]
 k=int(y[t].sum())
 v=list(map(int,x[t]))
 def score(v0):return sum(v0)-Fraction(k*(sum(v)-sum(v0)),len(v)-k)
 freq=Counter(map(score,itertools.combinations(v,k)))
 obs+=score(list(map(int,x[t][y[t]])))
 new=Counter()
 for i,ni in dist.items():
  for j,nj in freq.items():new[i+j]+=ni*nj
 dist=new
print('within-page diff',float(obs)/(10*y.sum()),'two-sided exact p',sum(n for s,n in dist.items() if abs(s)>=abs(obs))/sum(dist.values()),'configurations',sum(dist.values()))
