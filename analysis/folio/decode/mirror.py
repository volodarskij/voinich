from pathlib import Path
import numpy as np,sys
from collections import defaultdict
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'stage39'))
from source import load,write
data=defaultdict(list)
for r in load(D/'predictions.tsv'):
 p=r['id'].split('.')[0]
 data[p,r['family']].append([float(r['from_fold']),float(r['y']),int(r['target'])-float(r['base'])])
out=[]
for d in load(D.parent/'structure/surfaces/ZL-sheets.tsv'):
 for fam in sorted({k for p,k in data}):
  vals=[]
  for key in ['outer','inner']:
   a,b=[np.array(data[p,fam]) for p in d[key].split()]
   if len(a)<3 or len(b)<3:continue
   def sim(x,y):
    K=np.exp(-((x[:,None,0]-y[:,0])**2+(x[:,None,1]-y[:,1])**2)/.02)
    return (x[:,2]@K@y[:,2])/K.sum()
   flip=b.copy();flip[:,0]=1-flip[:,0]
   vals.append(sim(a,b)-sim(a,flip))
  if vals:out.append(dict(b=d['sheet'],family=fam,gain=np.mean(vals)))
write(D/'mirror.tsv',out)
for fam in sorted({r['family'] for r in out}):
 v=[r for r in out if r['family']==fam]
 q=np.array([r['b'][0] for r in v]);u=np.unique(q);y=np.array([r['gain'] for r in v])
 s=1-2*((np.arange(2**len(u))[:,None]>>np.arange(len(u)))&1);s=s[:,np.searchsorted(u,q)]
 print(fam,len(v),sum(y>0),y.mean(),np.mean(s@y>=y.sum()-1e-10))
