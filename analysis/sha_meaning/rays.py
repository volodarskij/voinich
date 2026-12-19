"""Read existing scans with OpenCV. Scalar contour-frequency measurements only."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import math, csv, sys
from pathlib import Path
from collections import Counter, defaultdict
import cv2
import numpy as np
from stars import BASE, RDIR, groups, marks, simulate, matching, table, N

RADIUS=np.arange(6,87,2)
K=np.arange(5,11)
PROBE=np.arange(144)*2*np.pi/144
SHIFT=np.arange(-12,13,3)
CX,CY=(s.ravel() for s in np.meshgrid(SHIFT,SHIFT))
POINTS=np.rint(RADIUS[:,None]*np.exp(1j*PROBE)).astype(np.complex64)
Y=(CY[:,None,None]+POINTS.imag[None,:,:]).astype(np.int32)
X=(CX[:,None,None]+POINTS.real[None,:,:]).astype(np.int32)
CENTRAL=np.exp(-.5*(CX**2+CY**2)/14**2)


def windows():
    for r in range(24,85,5):
        yield r,(RADIUS>=.38*r)&(RADIUS<=r*1.04)


def features(image,x,y):
    # Approximate angular Fourier amplitudes across bands of radii. Measurements
    # are evaluated at the possible original scan coordinates without redrawing.
    v=image[Y+y,X+x].astype(np.float32)
    bg=np.percentile(v[40],70)
    unit=max(6.,bg-np.percentile(v[40],12))
    contrast=np.clip((bg-v)/unit,0.,2.8)
    result=[]
    for ch in (contrast,np.abs(np.roll(contrast,-1,axis=-1)-np.roll(contrast,1,axis=-1))):
        spectrum=np.fft.rfft(ch,axis=2)/ch.shape[2]
        amplitude=spectrum[:,:,K]
        first=spectrum[:,:,0].real
        band=[]
        for r,which in windows():
            data=amplitude[:,which,:]
            v1=abs(data.mean(axis=1))
            v2=abs(data).mean(axis=1)
            norm=(.12+first[:,which].mean(axis=1))[:,None]**.6
            band.append(np.stack((v1,v1/norm,v2/norm),axis=2)*math.sqrt(r))
        result.append(np.stack(band,axis=1))
    # [center, radius, count, metric]
    return np.concatenate(result,axis=3)


def aggregate(matrix):
    res={}
    for j in range(matrix.shape[3]):
        val=matrix[:,:,:,j]*CENTRAL[:,None,None]**.45
        res['peak'+str(j)]=val.max(axis=(0,1))
        res['sum'+str(j)]=(val**6).mean(axis=(0,1))**(1/6)
    return res


def banned():
    return {k for mode in ('ZL','IT') for _,ps in groups(mode).items() if len(ps)>1 for k in ps}


def scan():
    cv2.setNumThreads(1)
    records=marks()
    rows=[]
    for oid in sorted(set(r[4] for r in records)):
        image=cv2.imread(str(RDIR/'scans'/(oid+'.jpg')),cv2.IMREAD_GRAYSCALE)
        assert image is not None
        for r in records:
            name,ring,pos,card,resource,x,y,ok=r[:8]
            if not x or oid!=resource:continue
            assert 100<x<image.shape[1]-100 and 100<y<image.shape[0]-100
            d=aggregate(features(image,x,y))
            rows.append([name,card,*(round(float(a),7) for ls in d.values() for a in ls)])
        del image
    table('rays_power.tsv','address card '+' '.join(key+'_'+str(k) for key in d for k in K),rows)


def scores():
    out={}
    with (BASE/'rays_power.tsv').open() as fp:
        for record in csv.DictReader(fp,delimiter='\t'):
            names=sorted({key.split('_')[0] for key in record if '_' in key})
            out[record['address']]={k:np.array([float(record[k+'_'+str(i)]) for i in K]) for k in names}
    return out


def develop():
    source=scores();hold=banned()
    x=[r for r in marks() if r[9] and r[0] not in hold]
    data=[]
    for key in next(iter(source.values())):
        arr=np.array([source[r[0]][key] for r in x])
        true=np.array([r[9] for r in x])
        hits=K[np.argmax(arr,axis=1)]==true
        counts=Counter(K[np.argmax(arr,axis=1)])
        data.append([key,len(x),sum(hits),*[int(hits[true==k].sum()) for k in K],*[counts[k] for k in K]])
    table('rays_calibration.tsv','method n hits h5 h6 h7 h8 h9 h10 p5 p6 p7 p8 p9 p10',data)
    for r in data:print(*r)


if __name__=='__main__':
    if 'check' not in sys.argv:scan()
    develop()
