from pathlib import Path
import numpy as np
from PIL import Image
P=Path(__file__).resolve().parent
pages=['f113r','f113v','f114r','f114v']
def ink(p):
 a=np.array(Image.open(P.parent/'stage38/cache'/(p+'.jpg')))[:,:,1]
 return a<123
def peaks(a):
 s=np.convolve(a.mean(1),np.ones(13)/13,'same')
 ys=[]
 for y in np.argsort(-s):
  if s[y]<.065:break
  if all(abs(y-t)>40 for t in ys):ys.append(int(y))
 return sorted(ys)
def extract():
 rows=[];features=[]
 for p in pages:
  A=ink(p)
  for start in range(330,2330,400):
   a=A[:,start:start+400]
   for y in peaks(a):
    if not 185<y<3330:continue
    band=a[y-15:y+16];v=band.sum(0)
    # Minimum cost partition, skip whitespace
    cost=np.zeros(401);prev=np.zeros(401,int)
    for i in range(1,401):
     if v[i-1]<=1 or i<13:
      cost[i]=cost[i-1]+v[i-1]*.55;prev[i]=i-1;continue
     j=np.arange(max(0,i-58),i-11)
     cand=cost[j]+1+((i-j-32)/16)**2
     k=cand.argmin();prev[i]=j[k];cost[i]=cand[k]+(.23*min(v[i-1],v[i]) if i<400 else 0)
    spans=[];i=400
    while i:
     j=prev[i]
     if i-j>=12:
      t=np.where(v[j:i]>1)[0]
      if len(t)>=7 and v[j:i].sum()>65:spans.append((j+t[0],j+t[-1]+1))
     i=j
    for l,r in reversed(spans):
     x=start+l;w=r-l
     strip=A[y-37:y+23,x:x+w]
     # pooled optical density, coarse shape and width
     z=strip[:,(np.arange(24)*w//24)].reshape(12,5,8,3).mean((1,3))
     features.append(np.r_[z.ravel(),w/32,z.mean(1)*1.5,z.mean(0)])
     rows.append([p,start,y,x,w])
 return np.array(rows),np.array(features,dtype='f')
def cluster(X,train,k):
 rng=np.random.default_rng(814+k);a=X[train];c=a[rng.choice(len(a),k,False)]
 for step in range(32):
  d=(c*c).sum(1)-2*a@c.T;lab=d.argmin(1)
  c=np.array([a[lab==i].mean(0) if np.any(lab==i) else a[rng.integers(len(a))] for i in range(k)])
 d=(c*c).sum(1)-2*X@c.T+(X*X).sum(1)[:,None]
 return d.argmin(1),d.min(1)
if __name__=='__main__':
 R,X=extract();print(R.shape)
 data=dict(R=R,X=X)
 for k in (12,24,48):
  for p in pages+['atlas']:
   lab,dist=cluster(X,R[:,0]!=p,k);data[p+str(k)]=lab
   if k==24 and p=='atlas':data['distance']=dist
 np.savez_compressed(P/'optical.npz',**data)
