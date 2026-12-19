from common import *
from multiprocessing import Pool
def norm(x):return x/x.sum(-1,keepdims=True)
def fit(ix,k,seed,steps=24):
 rng=np.random.default_rng(seed)
 idx=ix[np.argsort(-lens[ix])]
 pi=np.ones(k,'f')/k;A=norm(rng.gamma(.45,1,(k,k)).astype('f'));B=norm(rng.gamma(.4,1,(len(signs),k)).astype('f').T).T.copy()
 obs=[X[idx[lens[idx]>j],j] for j in range(max(lens[idx]))]
 for epoch in range(steps):
  ff=[]
  for j,o in enumerate(obs):
   f=norm((pi if not j else ff[-1][:len(o)]@A)*B[o])
   ff.append(f)
  b=np.ones_like(ff[0]);da=np.zeros_like(A);db=np.zeros_like(B)
  for j in reversed(range(len(obs))):
   o=obs[j];n=len(o);h=norm(ff[j]*b[:n])
   for v in np.unique(o):db[v]+=h[o==v].sum(0)
   if j:
    t=b[:n]*B[o];u=ff[j-1][:n]
    t/=np.maximum(1e-25,((u@A)*t).sum(1,keepdims=True))
    da+=u.T@t;b[:n]=t@A.T
  pi=norm(h.sum(0)+.2);A=norm(A*da+.1);B=norm(db.T+.05).T.copy()
 return pi,A,B
def predict(model,which):
 pi,A,B=model
 ids=np.where(split[qpos[:,0]]==which)[0];out=np.empty((len(ids),len(cols)))
 for i in np.unique(qpos[ids,0]):
  r=np.where(qpos[ids,0]==i)[0];s=X[i,:lens[i]]
  left=[pi]
  for v in s[:-1]:left.append(norm(left[-1]*B[v])@A)
  right=[np.ones(len(pi))]
  for v in s[:0:-1]:right.append(A@norm(right[-1]*B[v]))
  j=qpos[ids[r],1];out[r]=norm((np.array(left)[j]*np.array(right[::-1])[j])@B[cols].T)
 return out
def job(arg):
 k,seed=arg
 for stage in (1,2):
  model=fit(np.where(split<stage)[0],k,seed)
  q=predict(model,stage)
  np.savez_compressed(P/f'h{k}_{seed}_{stage}.npz',pi=model[0],A=model[1],B=model[2],q=q)
  print(k,seed,stage,flush=True)
if __name__=='__main__':
 with Pool(5) as pool:list(pool.imap_unordered(job,[(k,s) for k in [64,32,16,8,4,2] for s in [17,71]]))
