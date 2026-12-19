"""Trace radial stroke paths through gaps in MS 408. No input scan is changed."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import math, csv, ctypes as ct, subprocess, tempfile
from pathlib import Path
import cv2,numpy as np
from stars import RDIR, BASE, marks, table
from rays import K,banned

N=360; R=93; M=6
Z=np.rint(np.exp(2j*np.pi*np.arange(N)[:,None]/N)*np.arange(0,R+10))
DX=Z.real.astype(int);DY=Z.imag.astype(int)
PENALTY=(np.log(np.arange(M,R)/26.)/.78)**2
STRIDE=np.arange(1,35)
COSTS=[.22,.42,.75,.07,.10,.135,.17,.19]
PROM=[.12,.19,.26,.33,.07,.09,.15,.22]


def library(root):
    lib=Path(root)/'trace.so'
    subprocess.run(['g++','-std=c++17','-O3','-fPIC','-shared',str(BASE/'trace.cpp'),'-o',str(lib)],check=True)
    obj=ct.CDLL(str(lib))
    trace=obj.trace
    trace.argtypes=[ct.c_void_p,ct.c_int,ct.c_int,ct.c_int,ct.c_float,ct.c_void_p]
    trace.restype=None
    def solve(x,cost):
        x=np.require(x,np.float32,['C_CONTIGUOUS'])
        path=np.zeros(len(x),dtype=np.int32)
        trace(x.ctypes.data,len(x),x.shape[1],3*len(x),cost,path.ctypes.data)
        return path+M
    for tips in range(5,11):
        a=(25+7*np.cos(2*np.pi*tips*np.arange(N)/N)).round()
        energy=-(np.arange(M,R)[None,:]-a[:,None])**2
        out=solve(energy,.05)
        assert np.all(a==out) and len(angles(out,.19))==tips
    return solve


def angles(path,prom):
    sm=np.convolve(np.r_[path[-3:],path,path[:3]],np.array([1.,2.,3.,5.,3.,2.,1.])/17,mode='valid')
    mx=np.percentile(sm,90)
    peaks=np.flatnonzero((sm>np.roll(sm,1))&(sm>=np.roll(sm,-1))&(sm>.60*mx))
    if not len(peaks):return []
    apex=sm[peaks]
    left=sm[(peaks[:,None]-STRIDE)%N]
    right=sm[(peaks[:,None]+STRIDE)%N]
    through=np.maximum(np.min(left,axis=1),np.min(right,axis=1))
    near=np.maximum(np.max(left[:,:12],axis=1),np.max(right[:,:12],axis=1))
    keep=(apex>=near)&(apex-through>=mx*prom)
    return list(peaks[keep])


def measure(frame,x,y,solve):
    raw=frame[y+DY,x+DX].astype(float)
    ref=np.percentile(raw,73)
    ink=np.clip((ref-raw)/max(6.,ref-np.percentile(raw,12)),0.,2.8)
    leave=ink[:,M+3:R+3]+ink[:,M+6:R+6]+ink[:,M+9:R+9]
    edge=.65*ink[:,M:R]+.35*ink[:,M-1:R-1]-leave/3
    mass=ink[:,M:R]
    rows=[]
    for i,energy in enumerate((edge,mass)):
        reward=energy-.22*PENALTY
        for j,cost in enumerate(COSTS):
            path=solve(reward,cost)
            for k,pr in enumerate(PROM):
                tips=angles(path,pr)
                rows.append([i,j,k,len(tips),','.join('%d:%d'%(a,path[a]) for a in tips)])
    return rows


def compute():
    cv2.setNumThreads(1)
    records=marks();rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        solver=library(tmp)
        for oid in sorted(set(r[4] for r in records)):
            frame=cv2.imread(str(RDIR/'scans'/(oid+'.jpg')),cv2.IMREAD_GRAYSCALE)
            assert frame is not None
            for r in records:
                name,_,_,card,resource,x,y,ok=r[:8]
                if not x or oid!=resource:continue
                rows.extend([[name,card,*v] for v in measure(frame,x,y,solver)])
            del frame
    table('ray_paths.tsv','address card ink cost threshold count peaks',rows)


def get():
    from collections import defaultdict
    out=defaultdict(dict)
    with (BASE/'ray_paths.tsv').open() as fp:
        for r in csv.DictReader(fp,delimiter='\t'):
            out[r['address']][r['ink']+r['cost']+r['threshold']]=int(r['count'])
    return out


def develop():
    source=get();hold=banned()
    x=[r for r in marks() if r[9] and r[0] not in hold]
    data=[]
    for key in next(iter(source.values())):
        arr=np.array([source[r[0]][key] for r in x])
        true=np.array([r[9] for r in x])
        hits=arr==true
        data.append([key,len(x),sum(hits),*[int(hits[true==k].sum()) for k in K],round(arr.mean(),2)])
    table('ray_paths_calibration.tsv','method n hits h5 h6 h7 h8 h9 h10 mean',data)
    for r in sorted(data,key=lambda r:-r[2])[:7]:print(*r)


if __name__=='__main__':
    compute()
    develop()
