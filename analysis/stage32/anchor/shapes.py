#!/usr/bin/env python3
"""Compare tiny Yale IIIF regions in memory. Uses Pillow and NumPy, ./shapes.py --fetch for missing files."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter
import sys,json,hashlib,math
from urllib.request import urlopen
import itertools

HERE = Path(__file__).resolve().parent
REGIONS = {
    'R1':(1006187,'2290,740,84,84',315),
    'R2':(1006187,'2370,2035,84,84',225),
    'R3':(1006187,'1137,2160,84,84',135),
    'R4':(1006187,'883,964,84,84',45),
    'C38':(1006192,'303,1841,84,72',0),
    'C42':(1006192,'314,2094,84,64',0),
}
def load(tag):
    oid,box,rotation=REGIONS[tag]
    url=f'https://collections.library.yale.edu/iiif/2/{oid}/{box}/full/{rotation}/default.jpg'
    file=HERE/(tag+'.jpg')
    if not file.exists() and '--fetch' in sys.argv:
        with urlopen(url,timeout=30) as resp: file.write_bytes(resp.read())
    contents=file.read_bytes()
    img=Image.open(file).convert('L').filter(ImageFilter.GaussianBlur(1.3))
    return np.asarray(img,dtype=float),dict(url=url,sha256=hashlib.sha256(contents).hexdigest())

def ink(im,threshold,radius):
    # Keep only disk to avoid black rotated-image corners, rule lines and neighbors.
    ii,jj=np.indices(im.shape)
    keep=(ii-im.shape[0]/2)**2+(jj-im.shape[1]/2)**2<radius**2
    dark,bg=np.percentile(im[keep],[1,50])
    points=np.argwhere(keep & (im < bg - threshold*(bg-dark))).astype(float)
    points-=points.mean(axis=0)
    return points/(np.sum(points**2,axis=1).mean()**0.5)

def chamfer(a,b):
    # Align centroids and isotropic second moments only, never rotate to fit.
    dx=a[:,None,0]-b[None,:,0]
    dy=a[:,None,1]-b[None,:,1]
    d=np.sqrt(dx**2+dy**2)
    return float((d.min(axis=0).mean()+d.min(axis=1).mean())/2)

def tangent(points,tag):
    _,box,angle=REGIONS[tag]
    x,y,w,h=map(int,box.split(','))
    # Estimate tangent from radial position relative to the center of the rosette.
    rotation=-math.atan2(x+w/2-1742,1452-y-h/2)-math.radians(angle)
    c,s=math.cos(rotation),math.sin(rotation)
    return points@np.array([[c,-s],[s,c]])

def run():
    data={t:load(t) for t in REGIONS}
    results=[]
    for mode,rad,thr in itertools.product(["quadrant","tangent"],[30,31,32],[.25,.35,.45,.55,.65]):
        masks={k:ink(im,thr,rad) for k,(im,_) in data.items()}
        if mode=='tangent':
            for k in ('R1','R2','R3','R4'): masks[k]=tangent(masks[k],k)
        a,b=([chamfer(masks[col],masks['R'+str(j)]) for j in range(1,5)]
             for col in ['C38','C42'])
        results.append(dict(mode=mode,radius=rad,threshold=thr,C38=a,C42=b,
                            wins38=[x<y for x,y in zip(a,b)]))
    return dict(sources={k:m for k,(_,m) in data.items()},
                wins38={m:[sum(x['wins38'][i] for x in results if x['mode']==m) for i in range(4)]
                        for m in ['quadrant','tangent']},
                results=results)
if __name__=='__main__':print(json.dumps(run(),indent=2))
