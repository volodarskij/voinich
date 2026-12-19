from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent
src=P.parent/'optical5'
data=np.load(src/'optical.npz')
X=data['X'];pages=data['R'][:,0];ks=[48,64,96,128,256]
def cluster(x,train,k,seed):
 a=x[train];rng=np.random.default_rng(seed)
 c=a[rng.choice(len(a),k,False)]
 prev=None
 for _ in range(32):
  lab=((c*c).sum(1)-2*a@c.T).argmin(1)
  if np.array_equal(prev,lab):break
  prev=lab
  # Rows grouped by label in original order
  ix=np.argsort(lab,kind='stable');counts=np.bincount(lab,minlength=k)
  chunks=np.split(a[ix],counts.cumsum()[:-1])
  c=np.array([v.mean(0) if len(v) else a[rng.integers(len(a))] for v in chunks])
 return ((c*c).sum(1)-2*x@c.T).argmin(1).astype('int16')
if __name__=='__main__':
 import sys
 rep=int(sys.argv[1]);res={};s=814+1000*rep
 for p in np.unique(pages):
  tr=pages!=p
  parent=cluster(X[:,:117],tr,16,s+16);res[p+'base']=parent
  for k in ks:
   m=k//16;child=np.zeros_like(parent)
   for j in range(16):
    mask=parent==j
    child[mask]=j*m+cluster(X[mask],tr[mask],m,s+k+j)
   res[p+'tree'+str(k)]=child
   res[p+'flat'+str(k)]=cluster(X,tr,k,s+k)
   if k==48 and not rep:print(p,'control match',np.mean(res[p+'flat48']==data[p+'48']),flush=True)
  print(rep,p,flush=True)
 np.savez_compressed(P/f'codes{rep}.npz',**res)
