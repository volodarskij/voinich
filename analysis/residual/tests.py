import csv,itertools
import numpy as np
from pathlib import Path
P=Path(__file__).resolve().parent
M=list(csv.DictReader(open(P/'meta.tsv'),delimiter='\t'))
def col(k):return np.array([int(r[k]) for r in M])
page=np.unique([r['page'] for r in M],return_inverse=True)[1]
number=col('number');n=len(M);L=col('length');first=col('first')
mods=[2,3,5,6,8,16,32];keys=['surprise','squared','miss']+['mod'+str(k) for k in mods]
def save(name,h,rows):
 with open(P/(name+'.tsv'),'w') as f:
  w=csv.writer(f,delimiter='\t');w.writerow(h.split());w.writerows(rows)
def read(prefix):
 z=np.load(P/'input.npz')
 q,i,j,t,abc=[z[prefix+x] for x in ['q','i','j','t','labels']]
 q=q/q.sum(1,keepdims=True);assert np.all(q>0)
 i=np.searchsorted(col('id'),i);b=np.arange(len(i))
 ell=-np.log2(q);h=(ell*q).sum(1);u=ell[b,t]-h
 sq=u*u-((ell-h[:,None])**2*q).sum(1)
 idx=np.argsort(-q,axis=1,kind='stable');ranks=idx.argsort(1);rank=ranks[b,t]
 miss=(rank>0)-(1-q.max(1));F=[u,sq,miss]
 for m in mods:
  phi=np.exp(2j*np.pi*np.arange(q.shape[1])/m)
  F.append(phi[rank]-(phi[ranks]*q).sum(1))
 A=np.stack(F,1);w=np.zeros((n,L.max(),len(keys)),complex);w[i,j]=A
 mask=np.zeros(w.shape[:2],bool);mask[i,j]=True
 save(prefix+'residuals','line position actual forecast rank bits expected residual squareResidual missResidual '+' '.join(keys[3:]),([M[i[k]]['line'],j[k]+1,abc[t[k]],abc[idx[k,0]],rank[k],ell[k,t[k]],h[k],u[k],sq[k],miss[k],*[rank[k]%m for m in mods]] for k in b))
 return w,mask
def center(w,mask):
 a=w.copy()
 for p in range(4):
  idx=page==p
  if mask[idx].sum():a[idx]-=mask[idx,:,None]*w[idx].sum((0,1))/mask[idx].sum()
 return a
def stats(w,mask,part):
 # Cluster scores per line. Fourier test for phase synchrony; lag test for signed products.
 a=center(w,mask);items=[];names=[]
 for k in range(2,33):
  ph=np.exp(2j*np.pi*np.arange(a.shape[1])/k)
  v=np.einsum('rjf,j->rf',a,ph)
  # For complex residuals include both phase orientations
  u=np.einsum('rjf,j->rf',a,ph.conj())
  for j,key in enumerate(keys):
   items.append(np.column_stack([v[:,j].real,v[:,j].imag,u[:,j].real,u[:,j].imag]))
   names.append([part,'period',k,key,mask.sum(),abs(v[:,j].sum())/mask.sum()])
 for k in range(1,33):
  valid=mask[:,:-k]&mask[:,k:];cnt=valid.sum()
  if cnt<60 or (valid.sum(1)>0).sum()<25:continue
  x,y=a[:,:-k],a[:,k:]
  v=(x.conj()*y).sum(1)
  for j,key in enumerate(keys):
   items.append(np.column_stack([v[:,j].real,v[:,j].imag,np.zeros((n,2))]))
   names.append([part,'lag',k,key,cnt,v[:,j].real.sum()/cnt])
 return names,items
def run(w,mask,seed,control=False):
 rng=np.random.default_rng(seed);labels=[];items=[]
 for k in ([0] if control else [0,8]):
  j=np.arange(mask.shape[1]);ok=mask&(j>=k)&(j<L[:,None]-k)
  lab,A=stats(w*ok[:,:,None],ok,'all' if not k else 'trim')
  labels+=lab;items+=A
 G=np.stack(items,axis=1);G/=np.sqrt(np.maximum((G*G).sum((0,2)),1e-30))[None,:,None]
 B=4999 if not control else 999
 flips=rng.choice([-1.,1.],(B+1,n));flips[0]=1
 peak=np.zeros(B+1);tests=[]
 for j in range(0,len(labels),128):
  H=G[:,j:j+128]
  Z=((flips@H.reshape(n,-1)).reshape(B+1,-1,4)**2).sum(2)
  # Same normalization in all draws
  Z=(Z-1)/np.maximum(Z.std(0),1e-12)
  peak=np.maximum(peak,Z.max(1))
  tests.extend(zip(Z[0],(Z>=Z[0]).mean(0)))
 return [[*lab,t,u,(peak>=t-1e-10).mean()] for lab,(t,u) in zip(labels,tests)]
if __name__=='__main__':
 for pref in ['','h_']:
  w,mask=read(pref);rows=run(w,mask,733)
  save(pref+'search','part test k feature n effect Z p pMax',rows)
  print(pref,sorted(rows,key=lambda t:t[-1])[:3],flush=True)
 w,mask=read('');w[:,:,0]+=mask*np.cos(2*np.pi*np.arange(w.shape[1])/11)*.5
 rows=run(w,mask,77,True);print('control',next(r for r in rows if r[1:4]==['period',11,'surprise']))
