"""Estimate recto coordinates for mirrored verso. No word readings or image output."""
import csv, json, zipfile
from pathlib import Path
import numpy as np
import cv2 as cv
from concurrent.futures import ThreadPoolExecutor
from quick import SOURCE

BASE=Path(__file__).resolve().parent
SCANS=BASE.parent/'stage38/cache'
cv.setNumThreads(1)
STEP=4

def load(p):
    z=cv.imread(str(SCANS/(p+'.jpg')),cv.IMREAD_REDUCED_GRAYSCALE_4).astype('float32')
    if p.endswith('v'): z=np.ascontiguousarray(z[:,::-1])
    v=cv.GaussianBlur(z,(0,0),3.2)-cv.GaussianBlur(z,(0,0),.55)
    return np.clip(v,-5,8)

def match(a,b):
    # Source a (mirrored verso), target b (recto).
    ay,ax=a.shape; by,bx=b.shape
    c=np.array([bx-ax,by-ay])/2
    pts=[]
    r=48
    for j,y in enumerate(np.linspace(97,ay-97,8).astype(int)):
        for i,x in enumerate(np.linspace(100,ax-100,5).astype(int)):
            template=a[y-r:y+r,x-r:x+r]
            if template.std()<1: continue
            xx, yy=np.rint([x,y]+c).astype(int)
            left,top=max(0,xx-r-104),max(0,yy-r-72)
            region=b[top:yy+r+72,left:xx+r+104]
            t=cv.matchTemplate(region,template,cv.TM_CCOEFF_NORMED)
            yi,xi=np.unravel_index(t.argmax(),t.shape)
            X,Y=left+xi+r,top+yi+r
            pts.append([x,y,X,Y,t[yi,xi],(i+j)%2])
    return np.array(pts)

def fit(pts):
    # Almost rigid registration. Vote for a small rotation and displacement
    # then refine a local affine fit within 6 units of 4 pixels.
    if len(pts)<4:return None
    xy=pts[:,:2]; pos=pts[:,2:4]
    delta=pos-xy
    z=xy-xy.mean(axis=0)
    # Large baselines only, plausible differences in scale.
    i,j=np.where(np.triu(np.sum((xy[:,None]-xy[None,:])**2,axis=2)>140**2,1))
    if not len(i):return None
    v=xy[i]-xy[j]; w=pos[i]-pos[j]
    scale=(v*w).sum(1)/(v*v).sum(1)
    rot=(v[:,0]*w[:,1]-v[:,1]*w[:,0])/(v*v).sum(1)
    ok=(abs(scale-1)<.06)&(abs(rot)<.12)
    if not ok.any():return None
    M=np.zeros((len(i),2,2))
    M[:,0,0]=M[:,1,1]=scale-1
    M[:,1,0]=-rot; M[:,0,1]=rot
    shift=delta[i][:,None,:]+(xy[None]-xy[i][:,None,:])@M
    d2=np.sum((shift-delta[None])**2,axis=2)
    scores=(np.maximum(0,1-d2/8**2)*np.minimum(.30,pts[:,4])[None,:]).sum(1)
    mask=d2[np.argmax(scores*ok)]<8**2
    A=np.column_stack([xy,np.ones(len(xy))])
    for g in [8,6,6]:
        if mask.sum()<4:return None
        M=np.linalg.lstsq(A[mask],pos[mask],rcond=None)[0]
        if np.max(abs(M[:2]-np.eye(2)))>.12:return None
        err=np.linalg.norm(A@M-pos,axis=1)
        mask=err<=g
    return M

def process(n):
    v=load('f%dv'%n); r=load('f%dr'%n)
    pts=match(v,r)
    sums=[]
    # Validation checks on alternate patches never used in that fit.
    for h in [0,1]:
        train=pts[pts[:,5]==h]; test=pts[pts[:,5]!=h]
        M=fit(train)
        if M is None: sums.append(0);continue
        err=np.linalg.norm(np.c_[test[:,:2],np.ones(len(test))]@M-test[:,2:4],axis=1)
        sums.append(int((err<=6).sum()))
    model=fit(pts)
    if model is not None:
        err=np.linalg.norm(np.c_[pts[:,:2],np.ones(len(pts))]@model-pts[:,2:4],axis=1)
        good=err<=6
        model[2]*=STEP
        a=model.ravel().tolist()
        nn=int(good.sum())
        med=round(np.median(err[good])*STEP,2)
    else:
        a=['']*6; nn=med=0
    return [n,len(pts),nn,*sums,med,int(min(sums)>=3 and sum(sums)>=10 and nn>=12),*a]

def leaves():
    out=[]
    with zipfile.ZipFile(SOURCE) as f:
        for i in range(1,117):
            for side in 'rv':
                p=f'f{i}{side}'
                if not (SCANS/(p+'.jpg')).exists():break
                d=json.loads(f.read(f'data/v1/folio/{p}.json'))
                if d['panel'] is not None or d['shares_image_with']:break
            else:
                out.append(i)
    return out

if __name__=='__main__':
    with ThreadPoolExecutor(4) as pool:
        rows=list(pool.map(process,leaves()))
    header='leaf patches inliers hold1 hold2 median_px use m00 m01 m10 m11 tx ty'.split()
    with (BASE/'registration.tsv').open('w') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n'); w.writerow(header); w.writerows(rows)
    print('accepted',sum(r[6] for r in rows),'of',len(rows))
    print('validated',sum(r[3]+r[4] for r in rows),'of',sum(r[1] for r in rows))
