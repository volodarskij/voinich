from pathlib import Path
import numpy as np
from PIL import Image
P=Path(__file__).resolve().parent
pages=['f113r','f113v','f114r','f114v']
def ink(p):
 a=np.array(Image.open(P.parent/'stage38/cache'/(p+'.jpg')))[:,:,1]
 return a<148
def peaks(a):
 s=np.convolve(a.mean(1),np.ones(13)/13,'same')
 ys=[]
 for y in np.argsort(-s):
  if s[y]<.065:break
  if all(abs(y-t)>40 for t in ys):ys.append(int(y))
 return sorted(ys)
def cluster(X,train,k):
 rng=np.random.default_rng(814+k);a=X[train];c=a[rng.choice(len(a),k,False)]
 for step in range(32):
  d=(c*c).sum(1)-2*a@c.T;lab=d.argmin(1)
  c=np.array([a[lab==i].mean(0) if np.any(lab==i) else a[rng.integers(len(a))] for i in range(k)])
 d=(c*c).sum(1)-2*X@c.T+(X*X).sum(1)[:,None]
 return d.argmin(1),d.min(1)
import ctypes
fn=ctypes.CDLL(str(P.parent/'optical5/geometry.so')).geom
fn.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_void_p,ctypes.c_void_p]
fn.restype=None
def geom(a):
 a=np.ascontiguousarray(a,np.uint8);f=np.zeros(9,'f');g=np.zeros(a.shape[1]+1,'f')
 fn(a.ctypes.data,*a.shape,f.ctypes.data,g.ctypes.data)
 return f,g
def test():
 u=np.zeros((40,40),bool);u[7:31,7:31]=1;u[11:27,11:27]=0
 assert geom(u)[0][0]==1 and geom(u)[1][20]==1
 u[:]=0;u[19:22,4:36]=1;u[4:36,19:22]=1
 assert geom(u)[0][3]>=1
 t=np.eye(40,dtype=bool);assert geom(t)[0][6]>30 and geom(t[:,::-1])[0][8]>30
def split(band):
 _,guard=geom(band);v=band[8:39].sum(0)
 # Edge cost uses actual ink crossing the boundary, including the upper parts.
 cross=np.r_[0,(band[:,1:]&band[:,:-1]).sum(0),0]
 cost=np.zeros(401);prev=np.zeros(401,int)
 widths=np.arange(10,74)
 penalty=0.70+((widths-30)/15)**2
 for i in range(1,401):
  cost[i]=cost[i-1]+v[i-1]*1.25;prev[i]=i-1
  if i<10 or v[i-1]==0:continue
  j=i-widths[:i-9]
  vals=cost[j]+penalty[:len(j)]+.079*cross[j]+1.6*guard[j]
  k=vals.argmin()
  val=vals[k]+.079*cross[i]+1.6*guard[i]
  if val<cost[i]:cost[i]=val;prev[i]=j[k]
 spans=[];i=400
 while i:
  j=prev[i]
  if i-j>=10:
   t=np.where(v[j:i]>0)[0]
   if len(t)>=7 and v[j:i].sum()>52:spans.append((j+t[0],j+t[-1]+1))
  i=j
 return reversed(spans)
def extract():
 rows=[];features=[];stats=[]
 for p in pages:
  A=ink(p)
  for start in range(330,A.shape[1]-459 if A.shape[1]>3400 or extend else 2330,400):
   a=A[:,start:start+400]
   for y in peaks(a):
    if not 185<y<min(3330,A.shape[0]-32):continue
    for l,r in split(a[y-23:y+21]):
     x=start+l;w=r-l
     strip=A[y-37:y+23,x:x+w]
     z=strip[:,np.arange(24)*w//24].reshape(12,5,8,3).mean((1,3))
     old=np.r_[z.ravel(),w/32,z.mean(1)*1.5,z.mean(0)]
     # Local baseline from lower ink envelope of adjacent columns
     band=A[y-12:y+21,x-60:x+w+60]
     bottom=20-band[::-1].argmax(0);mask=band.sum(0)>=3
     base=int(np.median(bottom[mask])) if mask.any() else 12
     patch=A[y+base-48:y+base+10,x:x+w]
     f,_=geom(patch)
     hist=f[5:]/max(1,f[5:].sum())
     ys=np.where(patch.sum(1)>=max(2,w*.07))[0]
     high,low=(48-ys[0],ys[-1]-48) if len(ys) else (0,0)
     # Horizontal connectors and inner valleys suggest joined units
     body=patch[20:52];v=body.sum(0)
     bridge=(body[:,1:]&body[:,:-1]).sum(0)
     center=bridge[w//3:2*w//3]
     weak=center.min() if len(center) else 0
     joins=[int(v[0]>1 and A[y+base-28:y+base+4,x-1].any()),int(v[-1]>1 and A[y+base-28:y+base+4,x+w].any()),weak,int(w>=38 and 0<weak<=4)]
     extra=np.r_[min(2,f[0])*.65,min(1,f[1]/120),np.minimum(f[2:5],[5,3,7])*[.21,.28,.13],hist*2.5,high/28,low/16,np.array(joins)*[.32,.32,.06,.4]]
     features.append(np.r_[old,extra]);rows.append([p,start,y,x,w]);stats.append([*f,base,high,low,*joins])
 return np.array(rows),np.array(features,dtype='f'),np.array(stats)
if __name__=='__main__':
 test();R,X,F=extract();print(len(R),flush=True)
 data=dict(R=R,X=X,F=F)
 for k in (24,12,48):
  for p in pages+['atlas']:
   lab,dist=cluster(X,R[:,0]!=p,k);data[p+str(k)]=lab
   if k==24:
    if p=='atlas':data['distance']=dist
    else:data[p+'plain']=cluster(X[:,:117],R[:,0]!=p,k)[0]
  np.savez_compressed(P/'optical.npz',**data)
