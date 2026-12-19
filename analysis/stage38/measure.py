"""Trace measurements on the native Yale pixels. No editing or resampling of the photographs."""
from source import *
from PIL import Image
import numpy as np
import cv2 as cv
from multiprocessing import Pool
import hashlib,sys
cv.setNumThreads(1)
D=B/'ink'
symbols=['o','a','d','y','ch']
def measure(rgb):
 h,w,_=rgb.shape
 if min(h,w)<10 or max(h,w)>135:return
 z=rgb[:,:,1].copy()
 blurred=cv.GaussianBlur(z,(3,3),0.7)
 threshold,mask=cv.threshold(blurred,0,1,cv.THRESH_BINARY_INV|cv.THRESH_OTSU)
 vals=np.bincount(z.ravel(),minlength=256).cumsum()
 lo,hi=np.searchsorted(vals,[.06*h*w,.82*h*w])
 if hi-lo<28 or not .07<mask.mean()<.68:return
 cs,_=cv.findContours(mask,cv.RETR_LIST,cv.CHAIN_APPROX_NONE)
 parts=[c[:,0,:] for c in cs if len(c)>=18]
 if not parts:return
 xy=np.concatenate(parts);prev=np.concatenate([np.roll(c,6,0)for c in parts]);nxt=np.concatenate([np.roll(c,-6,0)for c in parts])
 # Prevent a crop edge from posing as a very straight ink stroke.
 ok=((xy[:,0]>0)&(xy[:,0]<w-1)&(xy[:,1]>0)&(xy[:,1]<h-1))
 if ok.sum()<10:return
 angles=[]
 for ends in (prev,nxt):
  x,y=(ends-xy)[ok].T
  angles.append((np.floor(np.arctan2(-y,x)*(6/np.pi)+.5).astype(int))%12)
 a,b=np.sort(angles,axis=0)
 hist=np.bincount(b*(b+1)//2+a,minlength=78)
 profile=np.sqrt(hist/hist.sum())
 ys,xs=np.where(mask)
 grid=np.bincount((ys*6//h)*6+xs*6//w,minlength=36)
 cell=np.sqrt(grid/grid.sum())
 dark=rgb[z<=lo].mean(axis=0)
 light=rgb[z>=hi].mean(axis=0)
 coeff=-np.log((dark+1)/(light+1))
 colour=np.r_[dark,coeff,coeff[0]-coeff[1],coeff[2]-coeff[1]]
 weight=np.array([mask.mean(),mask.sum()/len(xy),h,w,(hi-lo)/255])
 return np.r_[profile,cell,colour,light,weight].astype(np.float32)
def collect(page):
 path=B/'cache'/(page+'.jpg')
 f=fol(page);im=np.array(Image.open(path).convert('RGB'))
 info=[];features=[];used=Counter()
 for i,(w,g,box,tier,conf,trust)in enumerate(f['glyphs']):
  ix=f['words'][w];line=f['lines'][ix[1]]
  if g not in symbols or not box or tier!='T1'or line[1]!='P':continue
  x,y,j,k=box
  if min(x,y)<0 or k>im.shape[0]or j>im.shape[1]:continue
  a=measure(im[y:k,x:j])
  if a is None:continue
  def adj(d):
   z=i+d
   if z<0 or z>=len(f['glyphs'])or f['glyphs'][z][0]!=w:return '#'
   return f['glyphs'][z][1]
  features.append(a)
  info.append(dict(p=page,q=f['quire'],sheet=f['bifolio'],hand=f['hand'],line=line[0],word=ix[0],eva=ix[3],g=g,ix=i,x=x,y=y,w=j-x,h=k-y,tier=tier,confidence=conf,pre=adj(-1),post=adj(1),order=used[g]))
  used[g]+=1
 return info,np.array(features)
def main(pilot):
 pages=sorted({r.p for r in read()if r.kind.startswith('P')and r.q in ('M'if pilot else 'ABCDEFGMT')})
 for p in pages:fol(p)
 # Avoid sharing an open compressed-file cursor between workers when the folio cache fills.
 with Pool(5,initializer=reopen)as pool:res=pool.map(collect,pages)
 prefix='pilot' if pilot else 'all'
 out=sum((t for t,x in res),[]);x=np.concatenate([a for t,a in res])
 assert x.shape==(len(out),130)
 print(prefix,x.shape)
 write(D/(prefix+'.tsv'),out);np.savez_compressed(D/(prefix+'.npz'),x=x)
def reopen():
 import source
 source.zipv=zipfile.ZipFile(B.parent/'stage30/refs/explorer.zip')
 fol.cache_clear()
if __name__=='__main__':main('--pilot'in sys.argv)
