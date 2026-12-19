from source import *
from itertools import combinations,product
import numpy as np
from statistics import mean
D=B/'ink'
symbols=['o','a','d','y','ch']
groups=dict(hinge=(0,78),grid=(78,114),contrast=(117,122),background=(122,125),dark=(114,117),stroke=(125,127),box=(127,129))
def grp(name):
 r=load(D/(name+'.tsv'));x=np.load(D/(name+'.npz'))['x'].astype(float)
 return r,x
def transform(x,aa,cols=None):
 a,b=groups[aa];z=x[:,a:b]
 if aa in ('hinge','grid'):return z
 return np.clip((z-np.mean(z,axis=0))/np.maximum(np.std(z,axis=0),.0001),-4,4)
def fit(z,unbiased=False):
 if len(z)==0:raise ValueError('empty')
 av=z.mean(axis=0)
 return av,np.var(z,axis=0).sum()/(len(z)-1) if unbiased and len(z)>1 else 0
def dist(v,w):
 a,s=v;b,t=w
 return float(s+t-((a-b)**2).sum())
def vote(d):
 return .5 if abs(d)<1.e-10 else int(d>0)
def pilot():
 r,x=grp('pilot')
 rng=np.random.default_rng(3800);m=defaultdict(list)
 for i,t in enumerate(r):m[t['p'],t['g']].append(i)
 ps=sorted(set(p for p,g in m))
 k=Counter();out=[]
 for n in (10,30):
  for g in symbols:
   valid=[p for p in ps if len(m[p,g])>=n*2]
   if len(valid)<3:continue
   sel=np.asarray([[rng.choice(m[p,g],size=(2,n),replace=False)for p in valid]for _ in range(25)])
   for aa in groups:
    z=transform(x,aa)[sel].mean(axis=3)
    mat=((z[:,:,None,0]-z[:,None,:,1])**2).sum(axis=-1)
    true=mat.diagonal(axis1=1,axis2=2)
    hit=((mat>true[:,:,None]+1.e-10)+.5*(np.abs(mat-true[:,:,None])<=1.e-10)).sum(axis=-1)-.5
    out.append(dict(symbol=g,n=n,pages=len(valid),rep=25,kind=aa,rate=round(np.mean(hit/(len(valid)-1)),5)))
 write(D/'pilot_res.tsv',out)
if __name__=='__main__':pilot()
