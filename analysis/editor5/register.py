"""Independent landmark registration of 2014 MSI f1r to Yale, using measurements only."""
from sources import *
import numpy as np
import cv2 as cv
cv.setNumThreads(1)
BANDS=[int(m['band']) for m in read(IN/'f1r_msi.tsv')]
def tif(i):
    return next((IN/'raw').glob(f'*_{i:03d}_F.tif'))
def sensor(i):
    with Image.open(tif(i)) as im:
        a=np.array(im)
    assert a.dtype==np.uint16 and a.shape==(6132,8176)
    return a
def bdkn(im):
    x=im.astype('float32')
    mu=cv.blur(x,(39,39))
    hi=x-mu
    scale=cv.blur(abs(hi),(39,39))
    return np.clip(144+hi*29/np.maximum(np.median(scale)*.72,scale),0,255).astype('uint8')
def feats(a,ns=7500,sc=1):
    sift=cv.SIFT_create(nfeatures=ns,contrastThreshold=.05)
    kp,desc=sift.detectAndCompute(bdkn(a),None)
    return (np.asarray([k.pt for k in kp])+.5)*sc-.5,desc
def estimate():
    visible=cv.imread(str(scan('f1r')),1)[:,:,1]
    src,D=feats(visible)
    raw=sensor(4)
    dst,E=feats(cv.resize(raw,None,fx=.5,fy=.5,interpolation=cv.INTER_AREA),sc=2)
    cv.setRNGSeed(2605)
    knn=cv.FlannBasedMatcher(dict(algorithm=1,trees=5),dict(checks=128)).knnMatch(D,E,k=2)
    ii=[(m.queryIdx,m.trainIdx) for m,n in knn if m.distance<.79*n.distance]
    a,b=np.transpose(ii)
    x,y=src[a],dst[b]
    x,ix=np.unique(x,axis=0,return_index=True);y=y[ix]
    # The disputed word and neighbour are excluded from the fits.
    keep=~((x[:,0]>524)&(x[:,0]<985)&(x[:,1]>1780)&(x[:,1]<1930))
    M,s=cv.findHomography(x[keep],y[keep],cv.RANSAC,16,maxIters=10000,confidence=.999)
    if M is None:raise ValueError('no matches')
    dist=np.linalg.norm(cv.perspectiveTransform(x[None],M)[0]-y,axis=1)
    print(len(a),len(ix),s.sum(),M)
    print('near',np.percentile(dist[dist<25],[10,50,90]))
    valid=np.where(dist<25)[0]
    write(OUT/'msi_registration.tsv', [dict(x=round(x[j,0],4),y=round(x[j,1],4),X=round(y[j,0],4),Y=round(y[j,1],4),used=int(keep[j]),global_error=round(dist[j],4)) for j in valid])
    print('matches in 450px around target', np.sum(np.linalg.norm(x[valid]-[654,1855],axis=1)<450))
    print('centre',cv.perspectiveTransform(np.asarray([[[654.,1856.]]]),M))
if __name__=='__main__':
    estimate()
    write(OUT/'msi_hash.tsv', [dict(band=i,file=tif(i).name,sha256=sha(tif(i))) for i in BANDS])

