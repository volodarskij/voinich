"""Numerical measurements only. x,y refer to the unscaled vertical images."""
from source import *
from PIL import Image
import numpy as np
from numpy.fft import rfft2,irfft2
from hashlib import sha256
S=B/'samples'
def corr(x,y):
 return float(np.corrcoef(x.ravel(),y.ravel())[0,1])
def cc(X,Y):
    r,c=X.shape;h,w=Y.shape
    def box(I):
        I=np.pad(I,((1,0),(1,0))).cumsum(0).cumsum(1)
        return I[h:,w:]+I[:-h,:-w]-I[:-h,w:]-I[h:,:-w]
    total=box(X)
    var=np.maximum(1e-10,box(X**2)-total**2/Y.size)
    Y=Y-Y.mean()
    # Valid matches only. Wraparound excluded.
    return irfft2(rfft2(X)*rfft2(Y,s=X.shape,axes=(0,1)).conj(),s=X.shape,axes=(0,1))[:r-h+1,:c-w+1]/np.sqrt(var*np.sum(Y**2))
def peak(F,Y,pad):
 M=cc(F,Y)
 y,x=map(int,np.unravel_index(M.argmax(),M.shape))
 val=float(M[y,x]); M[max(0,y-6):y+7,max(0,x-6):x+7]=-1
 return x-pad,y-pad,round(val,4),round(float(M.max()),4)
def FMS(p):
 return sorted((B/'ms').glob('Voynich_'+p+'*.jpg'))[int(p=='17r')]
def path(p,b):
 return next((B/'raw').glob('Voynich_'+p+'*_%03d_F.tif'%b))
def fields(p):
 return ([(1300,1060,1560,1200),(2200,1020,2460,1180),(1900,1410,2160,1610)] if p=='17r' else [(2650,610,2850,790),(3400,970,3600,1100),(3240,1200,3450,1380)])
def local(p,b,i):
 with np.load(S/(p+'_%03d.npz'%b)) as v:return v[i].astype(float)
import os
def wrong():return os.environ.get('WRONG_EXIF')=='1'
def turn_for(p):return 1 if p=='116v' and not wrong() else 3
def jpeg(p):
 im=Image.open(FMS(p))
 tag=im.getexif().get(274)
 assert tag==(3 if p=='116v' else 1)
 V=np.asarray(im.convert('L'),dtype=float)
 return V[::-1,::-1] if tag==3 and not wrong() else V
if __name__=='__main__':
 for p in ['17r','116v']:
    a=jpeg(p)
    for b in [1,4,6,7,15]:
        for turn in [1,3]:
            z=[]
            for j,(x,y,X,Y) in enumerate(fields(p)):
                V=a[y:Y,x:X]; W=local(p,b,'w%d%d'%(turn,j))[25:-25,25:-25]
                z.append(peak(W,V,45))
            print(p,b,turn,z)
